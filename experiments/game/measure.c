/* Keep the fork parent small so Python's heap cannot inflate the CLI peak RSS. */
#define _DEFAULT_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 3) {
        fputs("Usage: measure MEASUREMENT_FILE COMMAND [ARG...]\n", stderr);
        return 2;
    }

    struct timespec start, end;
    if (clock_gettime(CLOCK_MONOTONIC, &start) < 0) {
        perror("clock_gettime");
        return 1;
    }
    pid_t process = fork();
    if (process < 0) {
        perror("fork");
        return 1;
    }
    if (process == 0) {
        execvp(argv[2], &argv[2]);
        perror("execvp");
        _exit(127);
    }

    int status;
    struct rusage usage;
    pid_t waited;
    do {
        waited = wait4(process, &status, 0, &usage);
    } while (waited < 0 && errno == EINTR);
    if (waited < 0 || clock_gettime(CLOCK_MONOTONIC, &end) < 0) {
        perror("measure process");
        return 1;
    }

    FILE *output = fopen(argv[1], "w");
    if (output == NULL) {
        perror("open measurement");
        return 1;
    }
    double ms = 1000.0 * (end.tv_sec - start.tv_sec) + (end.tv_nsec - start.tv_nsec) / 1000000.0;
    fprintf(output, "%.6f %ld\n", ms, usage.ru_maxrss);
    if (fclose(output) != 0) {
        perror("close measurement");
        return 1;
    }
    if (WIFEXITED(status)) {
        return WEXITSTATUS(status);
    }
    return 128 + WTERMSIG(status);
}
