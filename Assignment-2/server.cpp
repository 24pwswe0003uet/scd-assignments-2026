/*
 * server.cpp - Assignment 2: TCP server for multiple clients
 *
 * The main thread accepts connections. Each client is then served by its own
 * thread, so one slow client does not hold up the others.
 *
 * Every message is one line of text ending with '\n'. The server prints it and
 * sends one reply line back to the same client.
 */

#include <atomic>
#include <cctype>
#include <cerrno>
#include <csignal>
#include <cstring>
#include <functional>
#include <iostream>
#include <list>
#include <mutex>
#include <string>
#include <system_error>
#include <thread>

#include <arpa/inet.h>   // inet_ntop, htons, htonl
#include <netinet/in.h>  // sockaddr_in
#include <sys/socket.h>  // socket, bind, listen, accept, recv, send, shutdown
#include <unistd.h>      // close, sleep

const int PORT = 8000;
const std::size_t MAX_MESSAGE_SIZE = 1024;
const std::string QUIT_COMMAND = "/quit";

struct Client {
    int id;
    int socket;
    std::string address;
    bool finished = false;
    std::thread thread;
};

// Only the main thread adds or removes clients. The mutex protects the socket
// and finished fields, which client threads also change.
std::list<Client> clients;
std::mutex clients_mutex;

std::mutex output_mutex;

std::atomic<bool> stop_requested(false);
int server_socket = -1;

// Print one whole line at a time, so output from threads does not mix.
void print_line(const std::string& text)
{
    std::lock_guard<std::mutex> lock(output_mutex);
    std::cout << text << std::endl;
}

void print_error(const std::string& action)
{
    // Save the text first, because printing could change errno.
    const std::string reason = std::strerror(errno);
    print_line("Error: " + action + ": " + reason);
}

// Ctrl+C: shutting down the listening socket makes accept() return in the main
// thread. shutdown() is safe to call inside a signal handler.
void handle_stop_signal(int)
{
    const int saved_errno = errno;
    stop_requested = true;
    shutdown(server_socket, SHUT_RDWR);
    errno = saved_errno;
}

// Replace control characters, so a client cannot disturb the server's terminal.
std::string make_printable(std::string text)
{
    for (char& character : text) {
        if (std::iscntrl(static_cast<unsigned char>(character))) {
            character = '?';
        }
    }
    return text;
}

// send() may send only part of the data, so repeat until all of it is sent.
bool send_all(int socket, const std::string& data)
{
    std::size_t total_sent = 0;

    while (total_sent < data.size()) {
        // MSG_NOSIGNAL: return an error instead of raising SIGPIPE, which
        // would end the whole server if this client has disconnected.
        const ssize_t sent = send(socket, data.data() + total_sent,
                                  data.size() - total_sent, MSG_NOSIGNAL);
        if (sent == -1) {
            if (errno == EINTR) {
                continue;
            }
            return false;
        }
        total_sent += static_cast<std::size_t>(sent);
    }
    return true;
}

// Handle one complete message. Returns false when the client should be closed.
bool handle_message(const Client& client, const std::string& message)
{
    const std::string name = "Client " + std::to_string(client.id);

    if (message.size() > MAX_MESSAGE_SIZE) {
        print_line(name + " sent a message that is too long.");
        return send_all(client.socket, "ERROR: the limit is " +
                        std::to_string(MAX_MESSAGE_SIZE) + " bytes\n");
    }

    if (message == QUIT_COMMAND) {
        print_line(name + " asked to quit.");
        send_all(client.socket, "Goodbye " + name + "\n");
        return false;
    }

    print_line(name + ": " + make_printable(message));
    return send_all(client.socket, "ACK " + name + ": " + message + "\n");
}

// Receive data until the client quits, disconnects, or an error occurs.
void receive_messages(const Client& client)
{
    std::string pending;      // Received bytes that are not yet a full line.
    char buffer[512];

    while (true) {
        const ssize_t received = recv(client.socket, buffer, sizeof(buffer), 0);

        if (received == 0) {
            return;           // The client closed the connection.
        }
        if (received == -1) {
            if (errno == EINTR) {
                continue;
            }
            if (errno != ECONNRESET) {
                print_error("recv from client " + std::to_string(client.id));
            }
            return;
        }

        // One recv() may contain part of a message or several messages.
        pending.append(buffer, static_cast<std::size_t>(received));

        std::size_t newline;
        while ((newline = pending.find('\n')) != std::string::npos) {
            std::string message = pending.substr(0, newline);
            pending.erase(0, newline + 1);

            if (!message.empty() && message.back() == '\r') {
                message.pop_back();   // Some programs end lines with "\r\n".
            }
            if (!handle_message(client, message)) {
                return;
            }
        }

        // Limit memory use for a line that never ends. It stays longer than
        // the limit, so it is still rejected when its newline arrives.
        if (pending.size() > MAX_MESSAGE_SIZE + 1) {
            pending.resize(MAX_MESSAGE_SIZE + 2);
        }
    }
}

// The function that each client thread runs.
void serve_client(Client& client)
{
    receive_messages(client);
    print_line("Client " + std::to_string(client.id) + " disconnected.");

    std::lock_guard<std::mutex> lock(clients_mutex);
    close(client.socket);
    client.socket = -1;
    client.finished = true;
}

// Join and remove the threads of clients that have disconnected.
void remove_finished_clients()
{
    std::lock_guard<std::mutex> lock(clients_mutex);

    for (auto client = clients.begin(); client != clients.end();) {
        if (client->finished) {
            client->thread.join();
            client = clients.erase(client);
        } else {
            ++client;
        }
    }
}

void start_client(int client_socket, const sockaddr_in& address)
{
    static int next_id = 1;
    char ip[INET_ADDRSTRLEN] = "unknown";
    inet_ntop(AF_INET, &address.sin_addr, ip, sizeof(ip));

    std::lock_guard<std::mutex> lock(clients_mutex);
    clients.emplace_back();
    Client& client = clients.back();
    client.id = next_id++;
    client.socket = client_socket;
    client.address = std::string(ip) + ":" +
                     std::to_string(ntohs(address.sin_port));

    print_line("Client " + std::to_string(client.id) + " connected from " +
               client.address);
    try {
        client.thread = std::thread(serve_client, std::ref(client));
    } catch (const std::system_error& error) {
        print_line(std::string("Error: could not start a thread: ") +
                   error.what());
        close(client_socket);
        clients.pop_back();
    }
}

// Disconnect every client and wait for all threads to end.
void stop_all_clients()
{
    {
        std::lock_guard<std::mutex> lock(clients_mutex);
        for (Client& client : clients) {
            if (client.socket != -1) {
                // Wakes the thread if it is waiting in recv() or send().
                shutdown(client.socket, SHUT_RDWR);
            }
        }
    }
    // The threads need the mutex to finish, so it is not held here.
    for (Client& client : clients) {
        client.thread.join();
    }
    clients.clear();
}

// Create the listening socket. Returns false on error.
bool open_server_socket()
{
    server_socket = socket(AF_INET, SOCK_STREAM, 0);
    if (server_socket == -1) {
        print_error("socket");
        return false;
    }

    // Allow the server to restart at once after it has been stopped.
    const int enabled = 1;
    if (setsockopt(server_socket, SOL_SOCKET, SO_REUSEADDR, &enabled,
                   sizeof(enabled)) == -1) {
        print_error("setsockopt");
    }

    sockaddr_in address{};
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = htonl(INADDR_ANY);   // 0.0.0.0: all interfaces
    address.sin_port = htons(PORT);

    if (bind(server_socket, reinterpret_cast<sockaddr*>(&address),
             sizeof(address)) == -1) {
        print_error("bind to port " + std::to_string(PORT));
        close(server_socket);
        return false;
    }

    if (listen(server_socket, SOMAXCONN) == -1) {
        print_error("listen");
        close(server_socket);
        return false;
    }
    return true;
}

bool install_signal_handler()
{
    struct sigaction action{};
    action.sa_handler = handle_stop_signal;
    sigemptyset(&action.sa_mask);

    if (sigaction(SIGINT, &action, nullptr) == -1 ||
        sigaction(SIGTERM, &action, nullptr) == -1) {
        print_error("sigaction");
        return false;
    }
    return true;
}

void accept_clients()
{
    while (!stop_requested) {
        sockaddr_in address{};
        socklen_t address_size = sizeof(address);
        const int client_socket =
            accept(server_socket, reinterpret_cast<sockaddr*>(&address),
                   &address_size);

        if (client_socket == -1) {
            if (stop_requested || errno == EINTR) {
                continue;
            }
            print_error("accept");
            sleep(1);         // Avoid a fast loop if the error continues.
            continue;
        }

        remove_finished_clients();
        start_client(client_socket, address);
    }
}

int main()
{
    if (!open_server_socket()) {
        return 1;
    }
    if (!install_signal_handler()) {
        close(server_socket);
        return 1;
    }

    print_line("Server listening on 0.0.0.0:" + std::to_string(PORT) +
               " (Ctrl+C to stop)");
    accept_clients();

    print_line("Stopping server...");
    stop_all_clients();
    close(server_socket);
    print_line("Server stopped.");
    return 0;
}
