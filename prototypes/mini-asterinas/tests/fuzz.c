// SPDX-License-Identifier: MPL-2.0
/*
 * A random system-call tester. It looks for kernel panics, not for wrong results.
 *
 * usage: /init <first seed> <number of seeds> [<system calls per seed>]
 *
 * Every seed runs in its own process with its own random sequence, so a seed can be replayed.
 * Arguments are drawn from values that tend to break kernels: boundaries of integers and of
 * the address space, valid and invalid buffers, open and closed descriptors.
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static uint64_t state;
static uint64_t rnd(void)
{
	state ^= state << 13;
	state ^= state >> 7;
	state ^= state << 17;
	return state;
}

static char *area; /* 16 pages; the page after them is unmapped */
#define AREA (16 * 4096)

static const char *paths[] = {
	"/", ".", "..", "", "a", "a/b", "a/b/c", "b", "link", "/tmp", "/tmp/a", "/dev/null",
	"/dev/zero", "/dev/full", "/dev/tty", "/dev/urandom", "a/", "/init", "fifo", "a/../b",
	"//", "a//b", "link/x", "/dev/shm/x",
};
#define NPATHS (sizeof(paths) / sizeof(paths[0]))

static const uint64_t edges[] = {
	0, 1, 2, 3, 4, 7, 8, 9, 15, 16, 31, 32, 63, 64, 65, 127, 128, 255, 256, 511, 512, 1023, 1024,
	1025, 4095, 4096, 4097, 8192, 65535, 65536, 0x7fffffff, 0x80000000, 0xffffffff, 0x100000000,
	0x7fffffffefff, 0x7ffffffff000, 0x800000000000, 0x7fffffffffffffff, 0x8000000000000000,
	0xfffffffffffff000, 0xffffffffffffffff, 0xfffffffffffffffe, 0xffffffffffffff9c,
};
#define NEDGES (sizeof(edges) / sizeof(edges[0]))

static uint64_t arg(void)
{
	switch (rnd() % 12) {
	case 0: case 1:
		return edges[rnd() % NEDGES];
	case 2:
		return rnd() % 16; /* a descriptor or a small number */
	case 3:
		return 1ull << (rnd() % 64);
	case 4: case 5: case 6: {
		/* a buffer with small structured contents */
		char *p = area + rnd() % (AREA - 512);
		if (rnd() % 4)
			p = (char *)((uintptr_t)p & ~7ull);
		for (int i = 0; i < 8; i++) {
			uint64_t v = rnd() % 3 ? edges[rnd() % NEDGES] : rnd() % 32;
			if (rnd() % 4 == 0)
				v = (uint64_t)(uintptr_t)(area + rnd() % AREA);
			memcpy(p + i * 8, &v, 8);
		}
		return (uintptr_t)p;
	}
	case 7: case 8: {
		char *p = area + (rnd() % 200) * 256;
		strcpy(p, paths[rnd() % NPATHS]);
		return (uintptr_t)p;
	}
	case 9:
		return (uintptr_t)area + AREA - rnd() % 64; /* close to the unmapped page */
	case 10:
		return rnd() % 4096;
	default:
		return rnd();
	}
}

static const short calls[] = {
	0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21, 22, 24, 25, 26, 28,
	32, 33, 36, 38, 39, 57, 59, 61, 62, 63, 72, 74, 75, 76, 77, 79, 80, 81, 82, 83, 84, 85, 86, 87,
	88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 102, 104, 105, 106, 107, 108, 109, 110,
	111, 112, 113, 114, 117, 118, 119, 120, 121, 124, 127, 128, 131, 135, 157, 158, 160, 162, 186,
	200, 201, 202, 217, 218, 228, 229, 230, 234, 247, 257, 258, 260, 262, 263, 264, 265, 266, 267,
	268, 269, 271, 273, 284, 290, 292, 293, 302, 309, 316, 318, 322, 332, 435, 439,
};
#define NCALLS (sizeof(calls) / sizeof(calls[0]))

static void child(uint64_t seed, long count, int trace)
{
	state = seed * 0x9E3779B97F4A7C15ull + 1;
	char dir[64];
	snprintf(dir, sizeof(dir), "/tmp/f%llu", (unsigned long long)seed);
	mkdir(dir, 0777);
	if (chdir(dir))
		_exit(1);
	mkdir("a", 0777);
	close(open("b", O_CREAT | O_RDWR, 0666));
	symlink("a", "link");
	mkfifo("fifo", 0666);
	area = mmap(NULL, AREA + 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	munmap(area + AREA, 4096);
	int fds[2];
	if (pipe(fds) == 0)
		fcntl(fds[0], F_SETFL, O_NONBLOCK);
	open("b", O_RDWR);
	open("a", O_RDONLY | O_DIRECTORY);
	open("/dev/zero", O_RDWR);
	syscall(SYS_eventfd2, 3, O_NONBLOCK);
	alarm(2);
	for (long i = 0; i < count; i++) {
		long nr = calls[rnd() % NCALLS];
		uint64_t a[6];
		for (int j = 0; j < 6; j++)
			a[j] = arg();
		/* Memory is assumed to be abundant: do not ask for all of it. */
		if ((nr == SYS_ftruncate || nr == SYS_truncate) && a[1] < (1ull << 62) && a[1] > (1 << 20))
			a[1] &= 0xfffff;
		/* Do not kill the parent or wait long. */
		if ((nr == SYS_kill || nr == SYS_tkill) && (long)a[0] <= 2 && (long)a[0] != 0)
			a[0] = getpid();
		if (nr == SYS_kill && (int)a[0] == 0)
			a[1] = 0;
		if (trace)
			dprintf(1, "%ld(%llx,%llx,%llx,%llx,%llx,%llx)\n", nr, (long long)a[0], (long long)a[1],
				(long long)a[2], (long long)a[3], (long long)a[4], (long long)a[5]);
		syscall(nr, a[0], a[1], a[2], a[3], a[4], a[5]);
		if (nr == SYS_fork && getppid() != 1 && rnd() % 2)
			alarm(1);
	}
	_exit(0);
}

int main(int argc, char **argv)
{
	uint64_t first = argc > 1 ? strtoull(argv[1], NULL, 0) : 1;
	uint64_t seeds = argc > 2 ? strtoull(argv[2], NULL, 0) : 100;
	long count = argc > 3 ? atol(argv[3]) : 300;
	int trace = argc > 4;
	mkdir("/tmp", 0777);
	for (uint64_t seed = first; seed < first + seeds; seed++) {
		int status;
		printf("@@SEED %llu\n", (unsigned long long)seed);
		fflush(stdout);
		pid_t pid = fork();
		if (pid == 0) {
			setpgid(0, 0);
			child(seed, count, trace);
		}
		struct timespec tick = { 0, 2 * 1000 * 1000 }, begin, now;
		clock_gettime(CLOCK_MONOTONIC, &begin);
		while (waitpid(pid, &status, WNOHANG) != pid) {
			clock_gettime(CLOCK_MONOTONIC, &now);
			if (now.tv_sec - begin.tv_sec > 4) {
				printf("@@STUCK %llu\n", (unsigned long long)seed);
				break;
			}
			nanosleep(&tick, NULL);
		}
		kill(-pid, SIGKILL);
		kill(pid, SIGKILL);
		while (waitpid(-1, NULL, WNOHANG) > 0)
			;
	}
	printf("@@DONE\n");
	return 0;
}
