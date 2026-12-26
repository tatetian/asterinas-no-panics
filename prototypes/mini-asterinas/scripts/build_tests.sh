#!/bin/bash
# Builds build/regression.cpio (and build/ltp.cpio if LTP_DIR names an LTP installation).
# The test sources come unmodified from the pinned Asterinas tree.
set -e
cd "$(dirname "$0")/.."
SRC=$PWD/asterinas/test/initramfs/src/regression
OUT=$PWD/build/regression
rm -rf "$OUT"; mkdir -p "$OUT"/{etc,test,dev,tmp,bin,ext2}
# Some tests use /ext2 as their scratch directory. Here it is a directory of the ramfs.
cp asterinas/test/initramfs/etc/{passwd,group} "$OUT/etc/"
gcc -static -O1 -w -o "$OUT/init" tests/init.c

compile() { # compile <test path>
    local t=$1 dir=$(dirname "$1") flags="-static" src
    mkdir -p "$OUT/test/$dir"
    case $t in
        memory/mmap/*|hello_world/in_c_pie/*) flags="-static-pie -fPIE" ;;
        process/fork/fork) flags="-static -nostdlib" ;;
    esac
    src=$SRC/$t.c; [ -f "$src" ] || src=$SRC/$t.S
    # Match the working directory of the sources, whose includes are relative.
    (cd "$SRC/$dir" && gcc -w -D__asterinas__ -Wno-incompatible-pointer-types \
        "$src" -o "$OUT/test/$t" $flags -lpthread) || { echo "FAILED TO BUILD $t"; exit 255; }
}
export -f compile; export SRC OUT
# Helper programs that tests execute, but that are not tests themselves.
(grep -v '^#' tests/regression.list | cut -d' ' -f1; echo process/execve/hello; echo process/execve/execve_mt_child
 echo process/execve/execve_comm_child) | sort -u | xargs -P "$(nproc)" -I{} bash -c 'compile {}'
# "<name> <timeout> <directory> <program>": the suite's scripts run each test from its category.
grep -v '^#' tests/regression.list | awk '{ name=$1; d=name; sub("/.*", "", d); p="./" substr($0, length(d)+2); print name, 30, "/test/" d, p }' \
    > "$OUT/etc/regression.list"
(cd "$OUT" && find . | LC_ALL=C sort | cpio -o -H newc --quiet) > build/regression.cpio

if [ -n "$LTP_DIR" ]; then
    LTP=$PWD/build/ltp
    rm -rf "$LTP"; mkdir -p "$LTP"/{etc,ltp/testcases/bin,dev,tmp,bin}
    cp "$OUT/init" "$LTP/init"; cp "$OUT"/etc/{passwd,group} "$LTP/etc/"
    python3 scripts/select_ltp.py "$LTP_DIR" tests/ltp.list "$LTP"
    (cd "$LTP" && find . | LC_ALL=C sort | cpio -o -H newc --quiet) > build/ltp.cpio
fi
ls -la build/*.cpio
