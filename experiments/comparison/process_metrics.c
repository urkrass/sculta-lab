/* Measure a fresh native process without Python's memory image affecting peak RSS. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static double clock_ms(void) {
    struct timespec sample;
    if (clock_gettime(CLOCK_MONOTONIC, &sample) < 0) {
        perror("clock_gettime");
        exit(2);
    }
    return 1000.0 * sample.tv_sec + 0.000001 * sample.tv_nsec;
}

static double timeval_ms(struct timeval sample) {
    return 1000.0 * sample.tv_sec + 0.001 * sample.tv_usec;
}

int main(int argc, char *argv[]) {
    if (argc < 3) {
        fputs("Usage\nprocess_metrics LOG COMMAND [ARG ...]\n", stderr);
        return 2;
    }

    int log = open(argv[1], O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (log < 0) {
        perror("open log");
        return 2;
    }

    double start = clock_ms();
    pid_t child = fork();
    if (child < 0) {
        perror("fork");
        return 2;
    }
    if (child == 0) {
        if (dup2(log, STDOUT_FILENO) < 0 || dup2(log, STDERR_FILENO) < 0) {
            _exit(126);
        }
        close(log);
        execvp(argv[2], argv + 2);
        perror("execvp");
        _exit(127);
    }
    close(log);

    int status;
    struct rusage usage;
    if (wait4(child, &status, 0, &usage) < 0) {
        perror("wait4");
        return 2;
    }
    double elapsed = clock_ms() - start;
    int returncode = WIFEXITED(status) ? WEXITSTATUS(status) : -WTERMSIG(status);
    printf("{\"wall_ms\":%.3f,\"peak_rss_kib\":%ld,\"cpu_ms\":%.3f,\"returncode\":%d}\n",
           elapsed, usage.ru_maxrss, timeval_ms(usage.ru_utime) + timeval_ms(usage.ru_stime), returncode);
    return 0;
}
