// a signal handler corrupts the saved floating-point state before it returns
#include "repro.h"
#include <ucontext.h>
static void handler(int sig, siginfo_t *info, void *context)
{
	ucontext_t *uc = context;
	/* the header of the extended state follows the 512 bytes of the legacy area */
	memset((char *)uc->uc_mcontext.fpregs + 512, 0xff, 64);
}
int main(void)
{
	if (fork() == 0) {
		struct sigaction action = { .sa_sigaction = handler, .sa_flags = SA_SIGINFO };
		sigaction(SIGUSR1, &action, NULL);
		raise(SIGUSR1);
		_exit(0);
	}
	survived();
}
