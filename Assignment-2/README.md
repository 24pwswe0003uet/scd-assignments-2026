# Assignment 2: TCP Server for Multiple Clients

Software Construction and Development, Fall 2026

A C++ server listens on port 8000 and serves several Python clients at the same
time.

## Files

| File | Purpose |
|---|---|
| `server.cpp` | TCP server; one thread for each client |
| `client.py` | Client that sends messages and shows replies |
| `Makefile` | Compiles the server |
| `README.md` | This guide |

## How it works

1. The server calls `socket()`, `bind()` and `listen()` to open port 8000.
2. A client connects, and the server accepts it with `accept()`.
3. The server starts a new thread for that client.
4. The thread reads messages with `recv()` and answers with `send()`.
5. When the client leaves, the thread calls `close()`. Other clients continue.

TCP sends a stream of bytes and does not mark where a message ends. For this
reason, every message ends with a newline character. The server collects bytes
until it finds a newline, and only then handles the message.

## Compile

```bash
make
```

`make clean` deletes the compiled server.

## Run

Start the server in the first terminal:

```bash
./server
```

Start a client in a second terminal:

```bash
python3 client.py
```

Type a message and press Enter. The server sends back an acknowledgement:

```text
You: Hello
Server: ACK Client 1: Hello
```

## Run several clients

Open one more terminal for each client and run `python3 client.py` in each one.
The server gives every client its own number.

A server at another address can be given like this:

```bash
python3 client.py 192.168.1.10
```

## Network testing

The server was tested over the same Wi-Fi network using three physical
computers:

- Laptop 1: Ubuntu on WSL2, running the C++ server.
- Laptop 2: Windows PowerShell TCP client.
- Laptop 3: Windows PowerShell TCP client.

Both client laptops successfully connected and sent messages. A simultaneous
connection test also confirmed that both clients could remain connected,
send messages, and receive acknowledgements.

The server was stopped with Ctrl+C, and port 8000 was verified free afterward.

## Stop

- **One client:** type `/quit`. The other clients stay connected.
- **The server:** press Ctrl+C. It disconnects all clients and closes its
  sockets. A client notices this when it sends its next message.

## Limitations

- Messages can be up to 1024 bytes.
- Messages are not encrypted and there is no login. Use the server only on a
  trusted network.
- There is no limit on the number of clients.
- If a client's computer loses power or its network, the server may keep that
  connection open until the server stops.

## Troubleshooting

| Problem | What to do |
|---|---|
| `no server is running` | Start `./server` first. |
| `Address already in use` | Another program uses port 8000. Find it with `ss -ltnp`. |
| `The server closed the connection` | Restart the server, then the client. |
