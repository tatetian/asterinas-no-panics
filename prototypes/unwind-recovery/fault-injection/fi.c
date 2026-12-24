// Fault-injection driver for the unwinding experiment.
// Usage: fi <scenario> [kill|item]
//   (none)  the kernel recovers as its source does today
//   kill    improved recovery: a panic in a system call kills the whole process through the
//           normal exit path, and a panic in the timer softirq handler is caught there
//   item    as "kill", and each expired timer runs under its own catch
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define INJECT_MAGIC 0x41535400
#define MODE_MAGIC   0x41535401
#define F_SYSCALL    1
#define F_RENAME     2
#define F_TIMER      4
#define F_DESTRUCTOR 8
#define F_BATCH      16

static void arm(int bits) {
    if (prctl(INJECT_MAGIC, (unsigned long)bits, 0, 0, 0) != 0) {
        printf("RESULT: cannot arm injection (errno %d)\n", errno);
        exit(2);
    }
}
static void msleep(int ms) {
    struct timespec ts = { ms / 1000, (ms % 1000) * 1000000L };
    nanosleep(&ts, NULL);
}
// Waits up to `ms` for `pid` to be reaped. Returns 1 and the status if it was.
static int wait_for(pid_t pid, int ms, int *status) {
    for (int t = 0; t < ms; t += 50) {
        pid_t r = waitpid(pid, status, WNOHANG);
        if (r == pid) return 1;
        if (r < 0) { printf("  waitpid error: errno %d\n", errno); return -1; }
        msleep(50);
    }
    return 0;
}
static void describe(const char *who, int reaped, int status) {
    if (reaped == 1 && WIFSIGNALED(status))
        printf("  %s: reaped, killed by signal %d\n", who, WTERMSIG(status));
    else if (reaped == 1)
        printf("  %s: reaped, exit code %d\n", who, WEXITSTATUS(status));
    else
        printf("  %s: NOT reaped: it neither runs nor has exited\n", who);
}
// The kernel still works if a fresh process can be created, run and reaped.
static void sanity(void) {
    pid_t p = fork();
    if (p == 0) { getppid(); _exit(7); }
    int st = 0, r = wait_for(p, 3000, &st);
    printf("  sanity (fork, getppid, exit, wait): %s\n",
           (r == 1 && WIFEXITED(st) && WEXITSTATUS(st) == 7) ? "ok" : "FAILED");
}

// s1: a child panics inside a system call; the parent waits for it.
static void s_wait(void) {
    pid_t c = fork();
    if (c == 0) { arm(F_SYSCALL); getppid(); printf("  child: getppid returned?!\n"); _exit(0); }
    int st = 0, r = wait_for(c, 3000, &st);
    describe("child", r, st);
    printf("  kill(child, 0) = %d (errno %d)\n", kill(c, 0), errno);
    sanity();
    printf("RESULT s_wait: %s\n", r == 1 ? "parent was notified" : "parent would wait forever");
}

// s2: the child of a vfork panics; the parent of a vfork resumes only when the child
// exits or calls exec.
static void s_vfork(void) {
    pid_t p = fork();
    if (p == 0) {
        pid_t c = vfork();
        if (c == 0) { arm(F_SYSCALL); getppid(); _exit(0); }
        _exit(42);  // reached only if vfork returned in the parent
    }
    int st = 0, r = wait_for(p, 3000, &st);
    describe("process that called vfork", r, st);
    if (r != 1) {
        kill(p, SIGKILL);
        r = wait_for(p, 2000, &st);
        printf("  after SIGKILL:\n"); describe("process that called vfork", r, st);
    }
    sanity();
    printf("RESULT s_vfork: %s\n", r == 1 ? "vfork parent ended" : "vfork parent is stuck and cannot be killed");
}

// s3: one thread of a process panics in a system call; another thread joins it.
static void *thread_body(void *arg) { arm(F_SYSCALL); getppid(); return NULL; }
static void s_thread(void) {
    pid_t p = fork();
    if (p == 0) {
        pthread_t t;
        pthread_create(&t, NULL, thread_body, NULL);
        struct timespec ts; clock_gettime(CLOCK_REALTIME, &ts); ts.tv_sec += 2;
        int e = pthread_timedjoin_np(t, NULL, &ts);
        printf("  main thread: join %s; now calling exit\n", e == 0 ? "returned" : "timed out");
        _exit(e == 0 ? 10 : 11);  // 10: joined, 11: join timed out
    }
    int st = 0, r = wait_for(p, 5000, &st);
    describe("process with the panicking thread", r, st);
    if (r == 1 && WIFEXITED(st) && WEXITSTATUS(st) == 11)
        printf("  pthread_join on the dead thread never returns (timed out)\n");
    sanity();
    printf("RESULT s_thread: %s\n",
           (r == 1 && WIFSIGNALED(st)) ? "whole process killed" :
           (r == 1 && WEXITSTATUS(st) == 11) ? "process survives; joining the dead thread hangs" :
           (r != 1) ? "the process can no longer exit" : "other");
}

// s4: the panicking process holds the write end of a pipe; a reader waits for end-of-file.
static void s_pipe(void) {
    int fds[2]; pipe(fds);
    pid_t c = fork();
    if (c == 0) { close(fds[0]); arm(F_SYSCALL); getppid(); _exit(0); }
    close(fds[1]);
    struct pollfd pfd = { fds[0], POLLIN | POLLHUP, 0 };
    int n = poll(&pfd, 1, 3000);
    printf("  poll on the read end: %s\n", n > 0 ? "end-of-file arrived" : "timed out: no end-of-file");
    sanity();
    printf("RESULT s_pipe: %s\n", n > 0 ? "resources released" : "the dead process still holds the pipe open");
}

// s5: a panic between the two steps of a rename.
static int exists(const char *p) { struct stat st; return stat(p, &st) == 0; }
// Does the directory listing of `dir` contain `name`?
static int listed(const char *dir, const char *name) {
    DIR *d = opendir(dir); if (!d) return -1;
    struct dirent *e; int found = 0;
    while ((e = readdir(d))) if (!strcmp(e->d_name, name)) found = 1;
    closedir(d); return found;
}
static void s_rename(void) {
    mkdir("/tmp/fi_a", 0755); mkdir("/tmp/fi_b", 0755);
    int fd = open("/tmp/fi_a/data", O_CREAT | O_WRONLY, 0644);
    write(fd, "precious\n", 9); close(fd);
    printf("  before: a/data %d, b/data %d\n", exists("/tmp/fi_a/data"), exists("/tmp/fi_b/data"));
    pid_t c = fork();
    if (c == 0) { arm(F_RENAME); rename("/tmp/fi_a/data", "/tmp/fi_b/data"); _exit(0); }
    int st = 0, r = wait_for(c, 3000, &st);
    describe("process that called rename", r, st);
    int a = exists("/tmp/fi_a/data"), b = exists("/tmp/fi_b/data");
    int la = listed("/tmp/fi_a", "data"), lb = listed("/tmp/fi_b", "data");
    printf("  after, looked up by name (stat):  a/data %d, b/data %d\n", a, b);
    printf("  after, in the directory listing:  a/data %d, b/data %d\n", la, lb);
    // Is the file system still usable?
    fd = open("/tmp/fi_b/new", O_CREAT | O_WRONLY, 0644);
    printf("  creating a new file in the target directory: %s\n", fd >= 0 ? "ok" : "FAILED");
    if (fd >= 0) close(fd);
    sanity();
    printf("RESULT s_rename: %s\n",
           (!la && !lb && a) ? "the file is in neither directory listing, yet a lookup by name still finds it" :
           (!la && !lb) ? "the file is gone from both directories" :
           (la && !lb) ? "rename did not happen" : "rename completed");
}

// s6: a panic in the timer softirq while an unrelated process computes in user mode.
static void s_timer_victim(void) {
    pid_t b = fork();
    if (b == 0) { for (volatile unsigned long i = 0;; i++) { } }
    msleep(200);
    printf("  this process: pid %d; unrelated computing process: pid %d\n", getpid(), b);
    arm(F_TIMER);
    msleep(1500);
    int st = 0, r = wait_for(b, 500, &st);
    int alive = (r == 0) && kill(b, 0) == 0;
    describe("unrelated computing process", r, st);
    // Is it still making progress? Ask it to die; a live process is reaped at once.
    kill(b, SIGKILL);
    int r2 = wait_for(b, 2000, &st);
    printf("  after SIGKILL: %s\n", r2 == 1 ? "reaped (it was still running)" : "NOT reaped (it had been abandoned)");
    sanity();
    printf("RESULT s_timer_victim: %s\n", (r == 1) ? "the unrelated process was killed" :
           (r2 == 1) ? "the unrelated process survived" : "the unrelated process was abandoned by the kernel");
    (void)alive;
}

// s7: a panic in the timer softirq while nothing runs in user mode.
static void s_timer_idle(void) {
    arm(F_TIMER);
    msleep(2000);
    sanity();
    printf("RESULT s_timer_idle: the kernel survived\n");
}

// s8: a second panic in a destructor while the first panic is being unwound.
static void s_double(void) {
    pid_t c = fork();
    if (c == 0) { arm(F_SYSCALL | F_DESTRUCTOR); getppid(); _exit(0); }
    int st = 0, r = wait_for(c, 3000, &st);
    describe("child", r, st);
    sanity();
    printf("RESULT s_double: the kernel survived\n");
}

// s9: several timers expire together and the first one panics.
// Three processes sleep until the same instant; each exits when it wakes up.
static void s_batch(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    t.tv_nsec += 400 * 1000000L; if (t.tv_nsec >= 1000000000L) { t.tv_sec++; t.tv_nsec -= 1000000000L; }
    pid_t c[3];
    for (int i = 0; i < 3; i++) {
        c[i] = fork();
        if (c[i] == 0) { clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL); _exit(0); }
    }
    msleep(100);
    arm(F_BATCH);
    msleep(1500);
    int woke = 0, st;
    for (int i = 0; i < 3; i++) if (waitpid(c[i], &st, WNOHANG) == c[i]) woke++;
    printf("  sleepers that woke up on time: %d of 3\n", woke);
    msleep(3000);
    int late = 0;
    for (int i = 0; i < 3; i++) if (waitpid(c[i], &st, WNOHANG) == c[i]) late++;
    printf("  sleepers that woke up in the next three seconds: %d\n", late);
    for (int i = 0; i < 3; i++) kill(c[i], SIGKILL);
    msleep(500);
    int killed = 0;
    for (int i = 0; i < 3; i++) if (waitpid(c[i], &st, WNOHANG) == c[i]) killed++;
    printf("  sleepers that had to be killed, and could be: %d\n", killed);
    sanity();
    printf("RESULT s_batch: %d of 3 sleepers woke up; %d never did\n", woke + late, 3 - woke - late);
}

// s0: no fault, to check the harness itself.
static void s_none(void) { sanity(); printf("RESULT s_none: ok\n"); }

int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IONBF, 0);
    const char *s = argc > 1 ? argv[1] : "";
    int level = (argc > 2 && !strcmp(argv[2], "kill")) ? 1 : (argc > 2 && !strcmp(argv[2], "item")) ? 2 : 0;
    if (prctl(MODE_MAGIC, (unsigned long)level, 0, 0, 0) != 0) {
        printf("RESULT: this kernel has no injection support\n"); return 2;
    }
    printf("SCENARIO %s, recovery %s\n", s, level == 0 ? "as the source has it" : level == 1 ? "improved" : "improved, one catch per timer");
    if (!strcmp(s, "s_none")) s_none();
    else if (!strcmp(s, "s_wait")) s_wait();
    else if (!strcmp(s, "s_vfork")) s_vfork();
    else if (!strcmp(s, "s_thread")) s_thread();
    else if (!strcmp(s, "s_pipe")) s_pipe();
    else if (!strcmp(s, "s_rename")) s_rename();
    else if (!strcmp(s, "s_timer_victim")) s_timer_victim();
    else if (!strcmp(s, "s_timer_idle")) s_timer_idle();
    else if (!strcmp(s, "s_double")) s_double();
    else if (!strcmp(s, "s_batch")) s_batch();
    else { printf("unknown scenario\n"); return 2; }
    printf("DONE\n");
    return 0;
}
