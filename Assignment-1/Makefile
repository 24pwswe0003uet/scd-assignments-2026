# Assignment 1: POSIX Message Queues

CC     = gcc
CFLAGS = -Wall -Wextra -std=c11
# Needed on older Linux systems (glibc before 2.34); harmless on newer ones.
LDLIBS = -lrt

.PHONY: all clean

all: sender receiver

sender: sender.c
	$(CC) $(CFLAGS) -o sender sender.c $(LDLIBS)

receiver: receiver.c
	$(CC) $(CFLAGS) -o receiver receiver.c $(LDLIBS)

# Removes only the two generated programs.
clean:
	rm -f sender receiver
