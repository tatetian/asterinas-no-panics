// clone(CLONE_SETTLS) with a TLS base that is not a canonical address
#include "repro.h"
int main(void)
{
	long pid = syscall(SYS_clone, 0x80000 /* CLONE_SETTLS */ | SIGCHLD, 0, 0, 0, 1UL << 63);
	if (pid == 0)
		syscall(SYS_exit, 0);
	survived();
}
