"""Stack frame size of every function, read from its prologue (including stack probes)."""
import re, subprocess, sys, json
PRO = re.compile(r"\t(push|sub|movq|mov|cmp|jne|lea)\b")
def frames(elf):
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-C", elf], capture_output=True, text=True).stdout
    res = {}; cur = None; state = None
    for line in out.split("\n"):
        m = re.match(r"^[0-9a-f]+ <(.+)>:$", line)
        if m:
            cur = m.group(1); state = {"n": 0, "pushes": 0, "loop": 0, "subs": 0, "done": False}; res[cur] = state; continue
        if not cur or state["done"] or "\t" not in line: continue
        ins = line.split("\t", 1)[1].strip()
        state["n"] += 1
        if ins.startswith("push"): state["pushes"] += 8; continue
        m = re.match(r"sub\s+\$0x([0-9a-f]+),%r11", ins)
        if m: state["loop"] = int(m.group(1), 16); continue
        m = re.match(r"sub\s+\$0x([0-9a-f]+),%rsp", ins)
        if m:
            v = int(m.group(1), 16)
            if state["loop"] and v == 0x1000 and not state.get("loop_seen"): state["loop_seen"] = True
            else: state["subs"] += v
            continue
        if ins.startswith(("mov    %rsp,%r11", "movq   $0x0,(%rsp)", "cmp    %r11,%rsp", "jne", "mov    %rsp,%rbp")): continue
        state["done"] = True
    return {k: s["pushes"] + s["loop"] + s["subs"] for k, s in res.items()}
a = frames(sys.argv[1]); u = frames(sys.argv[2])
def summ(d):
    xs = sorted(d.values())
    return dict(functions=len(xs), total_bytes=sum(xs), ge_4k=sum(x >= 4096 for x in xs), ge_8k=sum(x >= 8192 for x in xs), ge_16k=sum(x >= 16384 for x in xs), largest=xs[-1])
print("abort :", summ(a)); print("unwind:", summ(u))
for name, d in (("abort", a), ("unwind", u)):
    print("--- largest frames,", name)
    for k, v in sorted(d.items(), key=lambda kv: -kv[1])[:8]: print(f"  {v:>7}  {k[:120]}")
both = [(u[k] - a[k], a[k], u[k], k) for k in u if k in a]
print("--- largest growth (same function in both builds)")
for d, x, y, k in sorted(both, reverse=True)[:12]: print(f"  +{d:>6}  {x:>6} -> {y:>6}  {k[:120]}")
print("functions in both:", len(both), " grew:", sum(d > 0 for d, *_ in both), " shrank:", sum(d < 0 for d, *_ in both))
json.dump({"abort": summ(a), "unwind": summ(u), "largest_growth": [[k, x, y] for d, x, y, k in sorted(both, reverse=True)[:40]]}, open("frames-summary.json", "w"), indent=1)
