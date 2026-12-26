# Assignment 1: POSIX Message Queues in Linux

Software Construction and Development, Fall 2026

## Objective

Write two separate C programs that communicate through a POSIX message queue:
one sends messages and the other receives them.

## Files

| File | Purpose |
|---|---|
| `sender.c` | Reads what you type and sends it to the queue |
| `receiver.c` | Creates the queue, prints messages, removes the queue |
| `Makefile` | Compiles both programs |
| `README.md` | This guide |

## What is a POSIX message queue?

A message queue is a mailbox managed by the Linux kernel. One program puts
messages in and another takes them out. The programs do not share memory; they
only need to know the queue's name.

Each message has a priority. Higher priorities are delivered first, and
messages with equal priority are delivered in the order they were sent.

## How the programs communicate

1. The receiver creates `/scd_assignment1_queue` with `mq_open()`.
2. The sender opens the same queue with `mq_open()`.
3. The sender sends each line you type with `mq_send()`.
4. The receiver waits in `mq_receive()` and prints each message.
5. When `/quit` arrives, the receiver removes the queue with `mq_unlink()`.
   Both programs close their own connection with `mq_close()`.

The queue holds up to 10 messages of up to 1024 bytes each. If it is full, the
sender tells you and tries again every second. All messages use priority 1, so
they stay in order.

## Compile

You need GCC and Make. In the project folder, run:

```bash
make
```

This runs:

```bash
gcc -Wall -Wextra -std=c11 -o sender sender.c -lrt
gcc -Wall -Wextra -std=c11 -o receiver receiver.c -lrt
```

You can also run `make sender` or `make receiver` to build one program, and
`make clean` to delete the two compiled programs.

## Run

Open two Linux terminals in the project folder.

Terminal 1, **start this first**:

```bash
./receiver
```

Terminal 2:

```bash
./sender
```

Type a message in Terminal 2 and press Enter. It should appear in Terminal 1.

## Stop

- **Normal way:** type `/quit` in the sender. Both programs stop and the queue
  is removed.
- **Ctrl+C in the receiver:** the receiver stops and removes the queue. Any
  messages it had not read yet are lost. The sender notices when you send the
  next message, tells you it was not sent, and stops.
- **Ctrl+D or Ctrl+C in the sender:** only the sender stops. You can start it
  again while the receiver is running.

## If the receiver crashes

The queue stays in the system after a crash. Start `./receiver` again: it
reuses the old queue and prints any unread messages first.

A running receiver keeps a lock on the queue, and Linux releases that lock when
the program ends. This is how a new receiver can tell a leftover queue from one
that is still in use.

## System calls and functions

A system call is a direct request to the Linux kernel. A library function is
ordinary code that may use system calls internally.

| Function | Used in | Purpose | On Linux |
|---|---|---|---|
| `mq_open()` | Both | Create or open the queue | Library function over the `mq_open` system call |
| `mq_send()` | Sender | Send a message | Library function over `mq_timedsend` |
| `mq_receive()` | Receiver | Receive a message | Library function over `mq_timedreceive` |
| `mq_close()` | Both | Close the queue descriptor | Library function over `close` |
| `mq_unlink()` | Receiver | Remove the queue name | Library function over the `mq_unlink` system call |
| `mq_getattr()` | Receiver | Read the settings of a recovered queue | Library function over `mq_getsetattr` |
| `flock()` | Receiver | Allow only one active receiver | System call, not part of POSIX |
| `fstat()` | Both | Detect a removed queue | Uses a file-status system call |
| `sigaction()` | Receiver | Handle Ctrl+C and similar signals | Uses `rt_sigaction` |
| `alarm()` | Receiver | Wake `mq_receive()` if a signal was missed | System call |
| `sleep()` | Sender | Wait one second before retrying | Library function |

On Linux a queue descriptor is also a file descriptor, so `flock()` and
`fstat()` accept it. POSIX does not guarantee this.

## Command-line utilities

| Command | Purpose |
|---|---|
| `make` | Compile both programs |
| `gcc --version` | Show the compiler version |
| `ls -l /dev/mqueue` | List existing POSIX message queues |
| `cat /dev/mqueue/scd_assignment1_queue` | Show the queue's state; `QSIZE` is the number of waiting bytes |
| `ps -C receiver,sender` | Show the running programs and their process numbers |
| `kill -INT <PID>` | Stop the receiver cleanly, like Ctrl+C |
| `man mq_overview` | Read the manual page about POSIX message queues |
| `sha256sum sender.c receiver.c Makefile` | Calculate checksums to see whether files changed |

`ipcs` does not list these queues. It shows System V IPC, which is a separate
system.

## Known limitations

- A message can be lost if the receiver stops at the exact moment between the
  sender's `fstat()` check and `mq_send()`. The next message detects the stop.
- Ctrl+C in the receiver discards unread messages.
- A crashed receiver leaves its queue behind until a new receiver recovers it or
  the system restarts.
- One `/quit` stops the receiver for all connected senders.
- Using `flock()` and `fstat()` on a queue relies on Linux behaviour.

## Troubleshooting

| Problem | What to do |
|---|---|
| `the queue does not exist` | Start `./receiver` before `./sender`. |
| `another receiver is already running` | Use that receiver, or stop it first. |
| `exists with different settings` | Another program may own the queue. Check before removing anything. |
| `Message not sent: the limit is 1024 bytes` | Send a shorter message. |
| `Queue is full. Waiting for the receiver...` | If the receiver crashed, start `./receiver` again. The sender then continues. |
| `the receiver has stopped` | Start `./receiver`, then `./sender`, and send the message again. |
| `the previous receiver was still closing` | Run `./receiver` again. |
| `Permission denied` from `mq_open` | Run both programs as the same user. |
| `Function not implemented` | The system has no POSIX message queue support. Use Linux or WSL2. |
