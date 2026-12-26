# SCD Assignments 2026

Source code for the Software Construction and Development (SCD) assignments,
Fall 2026.

| Directory | Contents | Status |
|---|---|---|
| [`Assignment-1/`](Assignment-1/) | Two C programs that communicate through a POSIX message queue | Complete |
| [`Assignment-2/`](Assignment-2/) | TCP server in C++ for multiple clients, with a Python client | Complete |
| [`Assignment-3/`](Assignment-3/) | Graphical calculator in Python with Tkinter | Complete |

## Assignment 1

| File | Purpose |
|---|---|
| `sender.c` | Sends typed messages to the queue |
| `receiver.c` | Creates the queue and prints messages |
| `Makefile` | Compiles both programs |
| `README.md` | How it works, how to run it, and its limitations |
| `Assignment_1_POSIX_Message_Queues_FINAL.pdf` | Final report (also as `.docx`) |
| `screenshots/` | Screenshots of the programs running |

Quick start on Linux or WSL:

```bash
cd Assignment-1
make
./receiver
```

Then, in another terminal:

```bash
cd Assignment-1
./sender
```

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

## Assignment 3

| File | Purpose |
|---|---|
| `calculator.py` | The calculator window |
| `calculator_engine.py` | The calculation and input rules |
| `tests/` | Tests for the rules and the window |
| `README.md` | How to run and use it, and its limitations |
| `Assignment_3_Calculator_Report.pdf` | Report |

Quick start on Windows, with Python and Tkinter installed:

```bash
cd Assignment-3
python calculator.py
```
