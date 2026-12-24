#!/usr/bin/env python3
"""Reads the cleaned serial logs in logs/ and writes results.json and results.md."""
import glob, json, os, re, statistics as st

here = os.path.dirname(os.path.abspath(__file__))
runs = {}
for f in sorted(glob.glob(os.path.join(here, "logs", "*.txt"))):
    m = re.match(r"(abort8|abort16|unwind16|lto8|abort8b)-(\d+)\.txt$", os.path.basename(f))
    if not m:
        continue
    v = re.findall(r"Simple syscall: ([0-9.]+) microseconds", open(f).read())
    assert len(v) == 1, f
    runs.setdefault(m.group(1), []).append((int(m.group(2)), round(float(v[0]) * 1000, 1)))

def stats(k):
    xs = [v for _, v in sorted(runs[k])]
    return {"runs": len(xs), "values_ns": xs, "median_ns": round(st.median(xs), 2),
            "mean_ns": round(st.mean(xs), 2), "sd_ns": round(st.pstdev(xs), 2),
            "min_ns": min(xs), "max_ns": max(xs)}

out = {k: stats(k) for k in ["abort8", "abort16", "unwind16", "abort8b", "lto8"]}
a8, a16, u16 = (out[k]["median_ns"] for k in ["abort8", "abort16", "unwind16"])
out["unwind16_vs_abort16_percent"] = round((u16 / a16 - 1) * 100, 1)
out["unwind16_vs_abort8_percent"] = round((u16 / a8 - 1) * 100, 1)
out["abort16_vs_abort8_percent"] = round((a16 / a8 - 1) * 100, 1)
out["lto8_vs_abort8b_percent"] = round((out["lto8"]["median_ns"] / out["abort8b"]["median_ns"] - 1) * 100, 1)
diffs = [round(u - a, 1) for (_, u), (_, a) in zip(sorted(runs["unwind16"]), sorted(runs["abort16"]))]
out["per_round_difference_unwind16_minus_abort16_ns"] = diffs
# Image sections, measured with readelf on the three kernels.
out["sections_bytes"] = {
    "abort16": {".text": 4579015, ".eh_frame_hdr": 84036, ".eh_frame": 481784, ".gcc_except_table": 0},
    "unwind16": {".text": 5339725, ".eh_frame_hdr": 100668, ".eh_frame": 651452, ".gcc_except_table": 303444},
}
out["image_file_bytes"] = {"abort16": 8561928, "unwind16": 10356368}
out["loaded_bytes"] = {"abort16": 6225304, "unwind16": 7478334}
json.dump(out, open(os.path.join(here, "results.json"), "w"), indent=1)

names = {"abort8": "Today's release build (aborts on panic, 8-page kernel stack)",
         "abort16": "Same, with a 16-page kernel stack",
         "unwind16": "Built with unwinding, 16-page kernel stack"}
md = ["| Kernel | Runs | Median | Lowest | Highest |", "|---|--:|--:|--:|--:|"]
for k in ["abort8", "abort16", "unwind16"]:
    s = out[k]
    md.append(f"| {names[k]} | {s['runs']} | {s['median_ns']:.2f} ns | {s['min_ns']:.1f} ns | {s['max_ns']:.1f} ns |")
open(os.path.join(here, "results.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))

# Second series: every kernel built in one directory, each run paired with a run of a
# reference kernel (the release build in another directory) to track drift.
sd = {}
for f in sorted(glob.glob(os.path.join(here, "logs", "sd-*.txt"))):
    m = re.match(r"sd-(\w+)-(\d+)\.txt$", os.path.basename(f))
    v = re.findall(r"Simple syscall: ([0-9.]+) microseconds", open(f).read())
    assert len(v) == 1, f
    sd.setdefault(m.group(1), {})[int(m.group(2))] = round(float(v[0]) * 1000, 1)
rows = [("pristine8", "ref1", "Aborts on panic, 8-page kernel stack"),
        ("abort16", "ref3", "Aborts on panic, 16-page kernel stack"),
        ("unwind16", "ref2", "Built with unwinding, 16-page kernel stack")]
md2 = ["| Kernel, built in the second directory | Runs | Median | Lowest | Highest | Reference kernel in the same rounds (median) |",
       "|---|--:|--:|--:|--:|--:|"]
out["same_directory"] = {}
for k, r, name in rows:
    xs = [sd[k][i] for i in sorted(sd[k])]; rs = [sd[r][i] for i in sorted(sd[r])]
    out["same_directory"][k] = {"values_ns": xs, "median_ns": st.median(xs), "reference_values_ns": rs,
                                "reference_median_ns": st.median(rs)}
    md2.append(f"| {name} | {len(xs)} | {st.median(xs):.2f} ns | {min(xs):.1f} ns | {max(xs):.1f} ns | {st.median(rs):.2f} ns |")
u, a16, p8 = (out["same_directory"][k]["median_ns"] for k in ["unwind16", "abort16", "pristine8"])
out["same_directory"]["unwind16_vs_abort16_percent"] = round((u / a16 - 1) * 100, 1)
out["same_directory"]["unwind16_minus_abort16_ns"] = round(u - a16, 2)
json.dump(out, open(os.path.join(here, "results.json"), "w"), indent=1)
open(os.path.join(here, "results-same-directory.md"), "w").write("\n".join(md2) + "\n")
print("\n".join(md2)); print(out["same_directory"]["unwind16_vs_abort16_percent"], out["same_directory"]["unwind16_minus_abort16_ns"])
print(json.dumps({k: v for k, v in out.items() if "percent" in k or "difference" in k}))
