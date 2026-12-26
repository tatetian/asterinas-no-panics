// not a crash: the fix for sigreturn_fpu.c must still restore the registers of the interrupted code
#include "repro.h"
#include <ucontext.h>
#include <immintrin.h>
static void handler(int sig) { __asm__ volatile("vpcmpeqd %%ymm3,%%ymm3,%%ymm3" ::: "xmm3"); }
__attribute__((target("avx2"))) int main(void)
{
	long in[4] = { 0x1111, 0x2222, 0x3333, 0x4444 }, out[4] = { 0 };
	long pid = getpid(), nr = 62 /* kill */;
	signal(SIGUSR1, handler);
	__asm__ volatile("vmovdqu %1, %%ymm3; syscall; vmovdqu %%ymm3, %0"
			 : "=m"(out), "+m"(in), "+a"(nr)
			 : "D"(pid), "S"((long)SIGUSR1)
			 : "rcx", "r11", "xmm3", "memory");
	if (memcmp(in, out, sizeof(in)) != 0) {
		printf("LOST %lx %lx %lx %lx\n", out[0], out[1], out[2], out[3]);
		return 1;
	}
	survived();
}
