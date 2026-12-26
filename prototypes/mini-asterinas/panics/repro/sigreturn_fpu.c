// a signal handler corrupts the saved floating-point state before it returns
#include "repro.h"
#include <ucontext.h>
static int which;
static void handler(int sig, siginfo_t *info, void *context)
{
	char *image = (char *)((ucontext_t *)context)->uc_mcontext.fpregs;
	if (which == 0) /* the header of the extended state, after the 512 bytes of the legacy area */
		memset(image + 512, 0xff, 64);
	else if (which == 1) /* MXCSR, whose high half is reserved */
		memset(image + 24, 0xff, 4);
	else /* everything the kernel saved */
		memset(image, 0xff, 512 + 64 + 256);
}
int main(void)
{
	for (which = 0; which < 3; which++) {
		if (fork() == 0) {
			struct sigaction action = { .sa_sigaction = handler, .sa_flags = SA_SIGINFO };
			sigaction(SIGUSR1, &action, NULL);
			raise(SIGUSR1);
			_exit(0);
		}
		waitpid(-1, NULL, 0);
	}
	survived();
}
