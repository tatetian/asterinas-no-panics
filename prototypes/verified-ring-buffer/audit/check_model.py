"""Independent integer-model checks; does not load or execute kernel code."""
from pathlib import Path
import re

spec = Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ring-buffer/specs/rb-specs/src/lib.rs').read_text()
pow2 = [int(x, 16) for x in re.findall(r'n == (0x[0-9a-fA-F]+)', spec)]
assert pow2 == [1 << i for i in range(64)]
page = 4096
max_bytes = 0x7FFF_FFFF_FFFF_F000
max_frames = 0x7_FFFF_FFFF_FFFF
assert max_frames * page == max_bytes
assert max_bytes == ((1 << 63) - 1) // page * page

# All counter pairs, including states violating FIFO occupancy, in an 8-bit analogue.
counter_cases = 0
fragment_cases = 0
for cap in (1 << i for i in range(8)):
    for head in range(256):
        for tail in range(256):
            length = min((tail - head) % 256, cap)
            assert 0 <= length <= cap
            assert 0 <= cap - length <= cap
            assert 0 <= (head & (cap - 1)) < cap
            assert 0 <= (tail & (cap - 1)) < cap
            counter_cases += 1
    for offset in range(cap):
        for count in range(cap + 1):
            if count > cap - offset:
                first = cap - offset
                second = count - first
                assert 0 < first < count
                assert offset + first == cap
                assert 0 < second <= cap
            else:
                assert offset + count <= cap
            fragment_cases += 1

# Boundary samples at actual word size, including zero-sized items and largest capacities.
boundary_cases = 0
word = 1 << 64
for cap in pow2:
    for item_size in (0, 1, 3, 4096, 8192, max_bytes // cap):
        nbytes = cap * item_size
        if nbytes > max_bytes:
            continue
        frames = max((nbytes + page - 1) // page, 1)
        assert 1 <= frames <= max_frames
        assert nbytes <= frames * page <= max_bytes
        for counter in (0, 1, cap - 1, cap, word - 2, word - 1):
            offset = counter & (cap - 1)
            assert (offset + 1) * item_size <= frames * page
            for count in (0, 1, cap - offset, cap):
                if count > cap - offset:
                    pieces = ((offset, cap - offset), (0, count - (cap - offset)))
                else:
                    pieces = ((offset, count),)
                for start, size in pieces:
                    assert (start + size) * item_size <= frames * page
            boundary_cases += 1

print(f'PASS: 64 power-of-two literals and exact page bound; {counter_cases} counter states; '
      f'{fragment_cases} fragment cases; {boundary_cases} 64-bit boundary samples.')
