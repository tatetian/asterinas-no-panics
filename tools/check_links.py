#!/usr/bin/env python3
"""Checks the book's internal links, anchors, includes, and leftover placeholders.

Run from `no-panic/` after `mdbook build`:  python3 tools/check_links.py
"""
import pathlib, re, sys
SRC = pathlib.Path('src')
def slug(h):
    h = re.sub(r'<[^>]+>', '', h)
    h = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', h).strip().lower()
    h = re.sub(r'[^\w\- ]', '', h, flags=re.U)
    return h.replace(' ', '-')
def expand(path, seen=()):
    text = path.read_text()
    def inc(m):
        t = (path.parent / m.group(1)).resolve()
        if not t.exists():
            bad.append(f'{path}: missing include {m.group(1)}'); return ''
        return expand(t, seen + (path,)) if t not in seen else ''
    return re.sub(r'\{\{#include ([^}\s]+)\}\}', inc, text)
bad = []; anchors = {}; texts = {}
chapters = [SRC / m for m in re.findall(r'\]\(([^)]+\.md)\)', (SRC / 'SUMMARY.md').read_text())]
for c in chapters:
    if not c.exists(): bad.append(f'SUMMARY: missing {c}'); continue
    t = expand(c); texts[c] = t
    body = re.sub(r'```.*?```', '', t, flags=re.S)
    ids = set(re.findall(r'<a id="([^"]+)"', body)); counts = {}
    for h in re.findall(r'^#{1,6}\s+(.*)$', body, flags=re.M):
        s = slug(h); n = counts.get(s, 0); counts[s] = n + 1
        ids.add(s if n == 0 else f'{s}-{n}')
    anchors[c.resolve()] = ids
for c, t in texts.items():
    body = re.sub(r'```.*?```', '', t, flags=re.S)
    body = re.sub(r'`[^`\n]*`', '', body)
    for target in re.findall(r'\]\(([^)\s]+)\)', body):
        if re.match(r'(https?:|mailto:)', target): continue
        f, _, a = target.partition('#')
        dest = (c.parent / f).resolve() if f else c.resolve()
        if f and not dest.exists(): bad.append(f'{c}: broken link {target}'); continue
        if a and dest.suffix == '.md':
            if dest not in anchors: bad.append(f'{c}: link to non-chapter {target}')
            elif a not in anchors[dest]: bad.append(f'{c}: missing anchor {target}')
    for ph in re.findall(r'\b(?:TODO|XXX|PLACEHOLDER|TBD)\b|[A-Z_]{4,}_(?:PLACEHOLDER|LIMITATION)', body):
        bad.append(f'{c}: placeholder {ph}')
print(f'chapters {len(chapters)} bad {len(bad)}')
for b in bad: print('  ', b)
sys.exit(1 if bad else 0)
