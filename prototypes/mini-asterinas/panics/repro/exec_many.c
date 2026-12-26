// many programs execute large empty files at the same time; each file needs no memory, so the kernel should not either
#include "repro.h"
int main(void)
{
	int fd = open("/tmp/big", O_CREAT | O_RDWR, 0755);
	ftruncate(fd, 128L << 20);
	pwrite(fd, "\x7f" "ELF\x02\x01\x01", 7, 0);
	close(fd);
	for (int i = 0; i < 40; i++)
		if (fork() == 0) {
			for (int j = 0; j < 5; j++)
				execl("/tmp/big", "/tmp/big", (char *)0);
			_exit(0);
		}
	while (waitpid(-1, 0, 0) > 0)
		;
	survived();
}
