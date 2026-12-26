/* SPDX-License-Identifier: MPL-2.0 */
/* Shared by the programs of this directory. Each runs as process 1 of a fresh kernel. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/uio.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

/* Waits for one child for at most two seconds, then reports that the kernel is still running. */
static void survived(void)
{
	struct timespec tick = { 0, 10 * 1000 * 1000 };
	for (int i = 0; i < 200 && waitpid(-1, NULL, WNOHANG) == 0; i++)
		nanosleep(&tick, NULL);
	printf("SURVIVED\n");
	fflush(stdout);
	_exit(0);
}
