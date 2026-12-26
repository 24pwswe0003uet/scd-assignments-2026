/*
 * sender.c - Assignment 1: POSIX Message Queues
 *
 * Reads lines typed by the user and sends each one to receiver.c through a
 * POSIX message queue. The receiver creates and removes the queue, so it must
 * be started first.
 */

/* Ask the headers for POSIX functions, because -std=c11 hides them. */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>      /* O_WRONLY, O_NONBLOCK */
#include <mqueue.h>     /* mq_open, mq_send, mq_close */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>   /* fstat */
#include <unistd.h>     /* sleep */

/* These three values must be the same in receiver.c. */
#define QUEUE_NAME       "/scd_assignment1_queue"
#define MAX_MESSAGE_SIZE 1024
#define QUIT_COMMAND     "/quit"

/*
 * Every message, including /quit, uses the same priority. The queue delivers
 * higher priorities first, so equal priorities keep messages in the order they
 * were typed and stop /quit from overtaking earlier messages.
 */
#define MESSAGE_PRIORITY 1

/* Room for the longest message plus the newline and the ending '\0'. */
#define INPUT_BUFFER_SIZE (MAX_MESSAGE_SIZE + 2)

/* Throw away the rest of a line that did not fit in the input buffer. */
static void discard_rest_of_line(void)
{
    int character;

    do {
        character = getchar();
    } while (character != '\n' && character != EOF);
}

/*
 * A removed queue has no name left, so its link count is 0. We could still send
 * to it, but nobody would ever read the message. (On Linux a queue descriptor
 * is a file descriptor, so fstat() accepts it.)
 */
static bool queue_was_removed(mqd_t queue)
{
    struct stat information;

    return fstat(queue, &information) == 0 && information.st_nlink == 0;
}

/* Send one message. Returns true on success and false on error. */
static bool send_message(mqd_t queue, const char *message)
{
    /* The '\0' is not sent: the receiver gets the length from mq_receive(). */
    size_t length = strlen(message);
    bool full_queue_reported = false;

    while (true) {
        if (queue_was_removed(queue)) {
            fprintf(stderr, "sender: the receiver has stopped. "
                            "This message was not sent.\n");
            return false;
        }

        if (mq_send(queue, message, length, MESSAGE_PRIORITY) == 0) {
            return true;
        }

        if (errno == EAGAIN) {
            /* The queue is full. Wait a second, then check and try again. */
            if (!full_queue_reported) {
                printf("Queue is full. Waiting for the receiver...\n");
                full_queue_reported = true;
            }
            sleep(1);
        } else if (errno != EINTR) {
            perror("sender: mq_send failed");
            return false;
        }
        /* EINTR: a signal interrupted the call, so try again. */
    }
}

/* Read and send lines until /quit, end of input, or an error. */
static bool run_input_loop(mqd_t queue)
{
    char input[INPUT_BUFFER_SIZE];

    while (true) {
        printf("You: ");
        fflush(stdout);

        /* fgets() never writes more than sizeof(input) bytes. */
        if (fgets(input, sizeof(input), stdin) == NULL) {
            if (ferror(stdin)) {
                perror("\nsender: could not read input");
                return false;
            }
            printf("\nEnd of input. The receiver is still running.\n");
            return true;
        }

        size_t length = strcspn(input, "\n");
        if (length > MAX_MESSAGE_SIZE) {
            /* The buffer filled up before the end of the line was reached. */
            discard_rest_of_line();
            fprintf(stderr, "Message not sent: the limit is %d bytes.\n",
                    MAX_MESSAGE_SIZE);
            continue;
        }
        input[length] = '\0';   /* Remove the newline. */

        if (length == 0) {
            continue;           /* Nothing was typed. */
        }

        if (!send_message(queue, input)) {
            return false;
        }

        if (strcmp(input, QUIT_COMMAND) == 0) {
            printf("Quit message sent. Closing sender.\n");
            return true;
        }
    }
}

int main(void)
{
    /* No O_CREAT here: only the receiver may create the queue. O_NONBLOCK
       makes mq_send() report a full queue instead of waiting forever. */
    mqd_t queue = mq_open(QUEUE_NAME, O_WRONLY | O_NONBLOCK);
    if (queue == (mqd_t)-1) {
        if (errno == ENOENT) {
            fprintf(stderr, "sender: the queue does not exist. "
                            "Start ./receiver first.\n");
        } else {
            perror("sender: mq_open failed");
        }
        return EXIT_FAILURE;
    }

    printf("Connected to queue %s\n", QUEUE_NAME);
    printf("Type a message and press Enter. Type %s to stop.\n", QUIT_COMMAND);

    bool success = run_input_loop(queue);

    /* Close our descriptor only. The receiver removes the queue itself. */
    if (mq_close(queue) == -1) {
        perror("sender: mq_close failed");
        success = false;
    }

    return success ? EXIT_SUCCESS : EXIT_FAILURE;
}
