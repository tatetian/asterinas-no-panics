// not a bug: shows that the runner reports a kernel that keeps running
#include "repro.h"
int main(void) { if (fork() == 0) _exit(0); survived(); }
