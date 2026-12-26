// execve of a sparse file whose size is close to the largest file size
#include "repro.h"
int main(void)
{
	if (fork() == 0) {
		int fd = open("/tmp/x", O_CREAT | O_RDWR, 0755);
		ftruncate(fd, 1L << 62);
		close(fd);
		execl("/tmp/x", "x", NULL);
		_exit(0);
	}
	survived();
}
