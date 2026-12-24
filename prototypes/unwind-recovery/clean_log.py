#!/usr/bin/env python3
"""Strips terminal escape sequences and the boot logo from a QEMU serial log."""
import re, sys

text = open(sys.argv[1], errors="replace").read()
text = re.sub(r"\x1b\[[0-9;=?]*[A-Za-z]", "", text).replace("\r", "")
lines = [l.rstrip() for l in text.split("\n")]
out = []
for l in lines:
    s = l.strip()
    if not s:
        continue
    # The logo is drawn with punctuation only.
    if re.fullmatch(r"[.:\-=+*#%@ ]+", s) or re.search(r"[.:\-=+*#]{6,}", s):
        continue
    out.append(l)
print("\n".join(out))
