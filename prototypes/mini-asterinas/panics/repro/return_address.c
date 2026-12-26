// the kernel returns to an instruction address that a program chose and the hardware does not accept
#include "repro.h"
#include <ucontext.h>
#include <sys/ucontext.h>
static void handler(int sig, siginfo_t *info, void *context)
{
	((ucontext_t *)context)->uc_mcontext.gregs[REG_RIP] = 1L << 62;
}
int main(void)
{
	if (fork() == 0) { /* returned to by sigreturn */
		struct sigaction action = { .sa_sigaction = handler, .sa_flags = SA_SIGINFO };
		sigaction(SIGUSR1, &action, NULL);
		raise(SIGUSR1);
		_exit(0);
	}
	waitpid(-1, NULL, 0);
	if (fork() == 0) { /* the address of a signal handler */
		signal(SIGUSR1, (void (*)(int))(1L << 62));
		raise(SIGUSR1);
		_exit(0);
	}
	waitpid(-1, NULL, 0);
	/* a system call whose next instruction would be past the end of user space; the last page
	   below the canonical limit should not be mappable, the one before it may be */
	for (long last = 0x7ffffffff000; last >= 0x7fffffffe000; last -= 4096) {
		if (fork() == 0) {
			unsigned char *page = mmap((void *)last, 4096, 7,
						   MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
			if (page == MAP_FAILED)
				_exit(1);
			page[4094] = 0x0f; /* syscall */
			page[4095] = 0x05;
			__asm__ volatile("jmp *%0" : : "r"(page + 4094), "a"(39L) : "rcx", "r11");
		}
		waitpid(-1, NULL, 0);
	}
	survived();
}
