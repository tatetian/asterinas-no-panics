// the command line names a program through /proc/self
// cmdline: init=/proc/self/exe
// expect: clean-fail
#include "repro.h"
int main(void) { survived(); }
