"""client.py - Assignment 2: TCP client

Sends each line typed by the user to the server and prints the reply.

Usage: python3 client.py [server address]
"""

import socket
import sys

DEFAULT_HOST = "127.0.0.1"
PORT = 8000
MAX_MESSAGE_SIZE = 1024
QUIT_COMMAND = "/quit"
TIMEOUT_SECONDS = 10


def exchange_messages(connection):
    """Send lines typed by the user until /quit or a disconnection."""
    # TCP does not keep message boundaries. readline() collects received data
    # until a complete line has arrived.
    with connection.makefile("rb") as replies:
        while True:
            message = input("You: ").strip()
            if not message:
                continue

            data = message.encode("utf-8", errors="replace")
            if len(data) > MAX_MESSAGE_SIZE:
                print(f"Message not sent: the limit is {MAX_MESSAGE_SIZE} bytes.")
                continue

            connection.sendall(data + b"\n")    # sendall() sends every byte.

            reply = replies.readline()
            if not reply.endswith(b"\n"):
                print("The server closed the connection.")
                return False
            print("Server:", reply.decode("utf-8", errors="replace").rstrip("\n"))

            if message == QUIT_COMMAND:
                return True


def main():
    if len(sys.argv) > 2:
        print("Usage: python3 client.py [server address]")
        return 1
    host = sys.argv[1] if len(sys.argv) == 2 else DEFAULT_HOST

    try:
        with socket.create_connection((host, PORT), TIMEOUT_SECONDS) as connection:
            print(f"Connected to {host}:{PORT}. Type {QUIT_COMMAND} to disconnect.")
            success = exchange_messages(connection)
    except (KeyboardInterrupt, EOFError):
        print("\nClient stopped.")
        return 0
    except ConnectionRefusedError:
        print(f"Could not connect: no server is running on {host}:{PORT}.")
        return 1
    except TimeoutError:
        print("The server did not respond in time.")
        return 1
    except OSError as error:
        print(f"Connection error: {error}")
        return 1

    print("Disconnected.")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
