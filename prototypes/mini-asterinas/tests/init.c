// SPDX-License-Identifier: MPL-2.0
/*
 * The first user program of a test boot.
 *
 * usage: /init <suite> <shard> <number of shards> [<name filter>]
 *
 * It runs every n-th test of /etc/<suite>.list and prints one line per test:
 *   @@RESULT <name> <exit code, or 128 + signal number, or "timeout">
 * When it exits, the kernel powers off.
 *
 * A line of the list is "<name> <timeout in seconds> <directory> <program> [<argument>...]".
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static char list[1 << 18];

static void run(char *line)
{
	char *argv[64], *save, *name, *dir;
	int argc = 0, status, limit;

	name = strtok_r(line, " ", &save);
	limit = atoi(strtok_r(NULL, " ", &save));
	dir = strtok_r(NULL, " ", &save);
	while (argc < 63 && (argv[argc] = strtok_r(NULL, " ", &save)))
		argc++;
	argv[argc] = NULL;

	printf("@@START %s\n", name);
	fflush(stdout);
	pid_t pid = fork();
	if (pid == 0) {
		setpgid(0, 0);
		if (chdir(dir) < 0) {
			perror("chdir");
			_exit(126);
		}
		execv(argv[0], argv);
		perror("execv");
		_exit(127);
	}
	struct timespec tick = { 0, 5 * 1000 * 1000 };
	struct timespec begin, now;
	clock_gettime(CLOCK_MONOTONIC, &begin);
	for (;;) {
		pid_t ret = waitpid(pid, &status, WNOHANG);
		if (ret == pid)
			break;
		clock_gettime(CLOCK_MONOTONIC, &now);
		if (ret < 0 || now.tv_sec - begin.tv_sec >= limit) {
			kill(-pid, SIGKILL);
			kill(pid, SIGKILL);
			/* Do not hang if the kernel cannot kill the test. */
			for (int i = 0; i < 200; i++) {
				if (waitpid(pid, &status, WNOHANG) == pid)
					break;
				nanosleep(&tick, NULL);
			}
			printf("\n@@RESULT %s timeout\n", name);
			fflush(stdout);
			return;
		}
		nanosleep(&tick, NULL);
	}
	kill(-pid, SIGKILL);
	while (waitpid(-1, NULL, WNOHANG) > 0)
		;
	printf("\n@@RESULT %s %d\n", name,
	       WIFEXITED(status) ? WEXITSTATUS(status) :
				   128 + WTERMSIG(status));
	fflush(stdout);
}

int main(int argc, char **argv)
{
	char path[64];
	if (argc < 4) {
		printf("usage: /init <suite> <shard> <shards> [<filter>]\n");
		return 1;
	}
	int shard = atoi(argv[2]), shards = atoi(argv[3]), index = 0;
	const char *filter = argc > 4 ? argv[4] : NULL;

	mkdir("/tmp", 0777);
	chmod("/tmp", 01777);
	mkdir("/dev/shm", 0777);
	chmod("/dev/shm", 01777);
	setenv("PATH", "/bin", 1);
	setenv("TMPDIR", "/tmp", 1);
	setenv("TEST_TMPDIR", "/tmp", 1);
	setenv("TEST_DIRECT", "0", 1);
	setenv("LTPROOT", "/ltp", 1);
	setenv("LTP_COLORIZE_OUTPUT", "0", 1);
	setenv("KCONFIG_SKIP_CHECK", "1", 1);

	snprintf(path, sizeof(path), "/etc/%s.list", argv[1]);
	int fd = open(path, O_RDONLY);
	if (fd < 0) {
		perror(path);
		return 1;
	}
	size_t len = 0;
	ssize_t n;
	while (len < sizeof(list) - 1 &&
	       (n = read(fd, list + len, sizeof(list) - 1 - len)) > 0)
		len += n;
	close(fd);

	char *save, *line = strtok_r(list, "\n", &save);
	for (; line; line = strtok_r(NULL, "\n", &save)) {
		if (filter) {
			size_t flen = strcspn(line, " ");
			if (strlen(filter) != flen ||
			    strncmp(line, filter, flen))
				continue;
		} else if (index++ % shards != shard) {
			continue;
		}
		run(line);
	}
	printf("@@DONE\n");
	fflush(stdout);
	return 0;
}
