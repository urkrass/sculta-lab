#define _DEFAULT_SOURCE
#include <errno.h>
#include <stdio.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 3) {
        fputs("usage: measure METRICS COMMAND [ARG ...]\n", stderr);
        return 125;
    }

    struct timespec start, end;
    clock_gettime(CLOCK_MONOTONIC, &start);
    pid_t child = fork();
    if (child == -1) {
        perror("fork");
        return 125;
    }
    if (child == 0) {
        execvp(argv[2], argv + 2);
        perror("execvp");
        _exit(127);
    }

    struct rusage usage;
    int status;
    pid_t finished;
    do {
        finished = wait4(child, &status, 0, &usage);
    } while (finished < 0 && errno == EINTR);
    clock_gettime(CLOCK_MONOTONIC, &end);
    if (finished < 0) {
        perror("wait4");
        return 125;
    }

    double elapsed_ms = (end.tv_sec - start.tv_sec) * 1000.0 + (end.tv_nsec - start.tv_nsec) / 1000000.0;
    FILE *metrics = fopen(argv[1], "w");
    if (!metrics) {
        perror("fopen");
        return 125;
    }
    fprintf(metrics, "{\"wall_ms\":%.3f,\"peak_rss_kib\":%ld}\n", elapsed_ms, usage.ru_maxrss);
    fclose(metrics);
    return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
}
