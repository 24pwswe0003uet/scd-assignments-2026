/*
 * receiver.c - Assignment 1: POSIX Message Queues
 *
 * Creates a POSIX message queue, prints every message that arrives, and
 * removes the queue when /quit is received or the user presses Ctrl+C.
 */

/* Ask the headers for POSIX functions, because -std=c11 hides them. */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>      /* O_CREAT, O_EXCL, O_RDONLY */
#include <mqueue.h>     /* mq_open, mq_receive, mq_close, mq_unlink */
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>   /* flock */
#include <sys/stat.h>   /* fstat, permission constants */
#include <unistd.h>     /* alarm */

/* These three values must be the same in sender.c. */
#define QUEUE_NAME       "/scd_assignment1_queue"
#define MAX_MESSAGE_SIZE 1024
#define QUIT_COMMAND     "/quit"

#define MAX_MESSAGES      10
#define QUEUE_PERMISSIONS (S_IRUSR | S_IWUSR)   /* 0600: only this user */

#define INVALID_QUEUE ((mqd_t)-1)

/* Set by the signal handler and checked by the receive loop. */
static volatile sig_atomic_t stop_requested = 0;

/*
 * A signal can arrive just after the loop checks stop_requested but before
 * mq_receive() starts waiting, and would then go unnoticed. alarm() sends
 * SIGALRM one second later, which interrupts mq_receive() in that case.
 */
static void handle_stop_signal(int signal_number)
{
    (void)signal_number;    /* Unused. */
    stop_requested = 1;
    alarm(1);
}

/* Make Ctrl+C, kill and closing the terminal end the program cleanly. */
static bool install_signal_handlers(void)
{
    struct sigaction action;

    memset(&action, 0, sizeof(action));
    action.sa_handler = handle_stop_signal;
    sigemptyset(&action.sa_mask);
    /* SA_RESTART is not set, so a signal makes mq_receive() return EINTR. */

    if (sigaction(SIGINT, &action, NULL) == -1 ||
        sigaction(SIGTERM, &action, NULL) == -1 ||
        sigaction(SIGHUP, &action, NULL) == -1 ||
        sigaction(SIGALRM, &action, NULL) == -1) {
        perror("receiver: sigaction failed");
        return false;
    }
    return true;
}

/*
 * Check a queue left by an earlier run. It is only safe to reuse if it has the
 * size this program expects.
 */
static bool check_existing_queue(mqd_t queue)
{
    struct mq_attr attributes;
    struct stat information;

    /* A link count of 0 means the previous receiver removed the queue while we
       were opening it. No sender could ever find it, so do not use it. */
    if (fstat(queue, &information) == -1) {
        perror("receiver: fstat failed");
        return false;
    }
    if (information.st_nlink == 0) {
        fprintf(stderr, "receiver: the previous receiver was still closing. "
                        "Please run ./receiver again.\n");
        return false;
    }

    if (mq_getattr(queue, &attributes) == -1) {
        perror("receiver: mq_getattr failed");
        return false;
    }

    if (attributes.mq_maxmsg != MAX_MESSAGES ||
        attributes.mq_msgsize != MAX_MESSAGE_SIZE) {
        fprintf(stderr,
                "receiver: queue %s exists with different settings, so it may\n"
                "belong to another program. It was not changed.\n",
                QUEUE_NAME);
        return false;
    }

    printf("Recovered a queue left by an earlier run (%ld unread message(s)).\n",
           attributes.mq_curmsgs);
    return true;
}

/*
 * Create the queue, or recover one left behind by a crashed receiver.
 *
 * A running receiver holds a lock on the queue. Linux releases the lock
 * automatically when a process ends, even after a crash. So for a queue that
 * already exists:
 *   - lock is taken -> another receiver is running: leave its queue alone.
 *   - lock is free  -> the queue is stale: reuse it, keeping unread messages.
 */
static mqd_t open_receive_queue(void)
{
    struct mq_attr attributes;
    bool already_existed = false;

    memset(&attributes, 0, sizeof(attributes));
    attributes.mq_maxmsg = MAX_MESSAGES;
    attributes.mq_msgsize = MAX_MESSAGE_SIZE;

    /* O_EXCL makes creation fail if the queue already exists. */
    mqd_t queue = mq_open(QUEUE_NAME, O_CREAT | O_EXCL | O_RDONLY,
                          QUEUE_PERMISSIONS, &attributes);
    if (queue == INVALID_QUEUE && errno == EEXIST) {
        already_existed = true;
        queue = mq_open(QUEUE_NAME, O_RDONLY);
    }
    if (queue == INVALID_QUEUE) {
        perror("receiver: mq_open failed");
        return INVALID_QUEUE;
    }

    /* On Linux a queue descriptor is a file descriptor, so flock() accepts it.
       LOCK_NB means "do not wait if someone else holds the lock". */
    if (flock(queue, LOCK_EX | LOCK_NB) == -1) {
        if (errno == EWOULDBLOCK) {
            fprintf(stderr, "receiver: another receiver is already running.\n");
        } else {
            perror("receiver: could not lock the queue");
        }
        mq_close(queue);
        return INVALID_QUEUE;
    }

    if (already_existed && !check_existing_queue(queue)) {
        mq_close(queue);
        return INVALID_QUEUE;
    }

    return queue;
}

/* Print messages until /quit, a stop signal, or an error. */
static bool run_receive_loop(mqd_t queue)
{
    /* mq_receive() needs at least MAX_MESSAGE_SIZE bytes. The extra byte is
       for the '\0' that turns the received bytes into a C string. */
    char message[MAX_MESSAGE_SIZE + 1];

    while (!stop_requested) {
        unsigned int priority;
        ssize_t length = mq_receive(queue, message, MAX_MESSAGE_SIZE, &priority);

        if (length == -1) {
            if (errno == EINTR) {
                continue;   /* Interrupted: the loop checks stop_requested. */
            }
            perror("receiver: mq_receive failed");
            return false;
        }
        message[length] = '\0';

        if (strcmp(message, QUIT_COMMAND) == 0) {
            printf("Quit message received.\n");
            return true;
        }

        printf("Received (priority %u): %s\n", priority, message);
        fflush(stdout);
    }

    printf("\nStop signal received.\n");
    return true;
}

/*
 * Remove the queue name, then close our descriptor. Unlinking first matters:
 * closing releases the lock, and a new receiver could then claim the queue
 * just before we removed it.
 */
static bool clean_up_queue(mqd_t queue)
{
    bool success = true;

    if (mq_unlink(QUEUE_NAME) == -1) {
        perror("receiver: mq_unlink failed");
        success = false;
    }
    if (mq_close(queue) == -1) {
        perror("receiver: mq_close failed");
        success = false;
    }
    return success;
}

int main(void)
{
    if (!install_signal_handlers()) {
        return EXIT_FAILURE;
    }

    mqd_t queue = open_receive_queue();
    if (queue == INVALID_QUEUE) {
        return EXIT_FAILURE;
    }

    printf("Waiting for messages on %s (Ctrl+C to stop)\n", QUEUE_NAME);
    fflush(stdout);

    bool success = run_receive_loop(queue);

    if (clean_up_queue(queue)) {
        printf("Queue closed and removed.\n");
    } else {
        success = false;
    }

    return success ? EXIT_SUCCESS : EXIT_FAILURE;
}
