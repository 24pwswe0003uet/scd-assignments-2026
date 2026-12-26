# SCD Assignments 2026

Source code for the Software Construction and Development (SCD) assignments,
Fall 2026.

| Directory | Contents | Status |
|---|---|---|
| [`Assignment-2/`](Assignment-2/) | TCP server in C++ for multiple clients, with a Python client | Complete |
| [`Assignment-3/`](Assignment-3/) | Reserved for Assignment 3 | Not started |

## Assignment 2

| File | Purpose |
|---|---|
| `server.cpp` | TCP server on port 8000; one thread for each client |
| `client.py` | Client that sends messages and shows replies |
| `Makefile` | Compiles the server |
| `README.md` | How it works, how to run it, and its limitations |

Quick start on Linux or WSL:

```bash
cd Assignment-2
make
./server
```

Then, in another terminal:

```bash
cd Assignment-2
python3 client.py
```
