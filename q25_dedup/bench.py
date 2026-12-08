
import time

import cases
import core


def baseline(seq):
    """现状实现：为了扫描前缀先拷一份输入，再逐元素线性查找。"""
    items = list(seq)
    out = []
    probe = 0
    peak = 0
    for x in items:
        prefix = out[:]
        live = len(items) + len(prefix) + len(out)
        if live > peak:
            peak = live
        probe += len(prefix)
        if x not in prefix:
            out.append(x)
    return out, probe, peak


def main():
    for name in ("short", "mixed", "skew"):
        c = cases.dedup_case(name)
        t0 = time.perf_counter()
        want, b_probe, b_peak = baseline(c["seq"])
        tb = time.perf_counter() - t0
        core.reset_stats()
        t0 = time.perf_counter()
        got = core.dedup(c["seq"])
        tc = time.perf_counter() - t0
        st = core.stats()
        print("case=%-6s n=%5d uniq=%4d  same=%s  speedup=%.1fx (%.2fms->%.3fms)  "
              "probe=%.0fx  peak=%d/%d=%.2f"
              % (name, c["count"], c["uniq"], got == want,
                 (tb / tc) if tc > 0 else float("inf"), tb * 1e3, tc * 1e3,
                 b_probe / float(max(1, st["probe"])),
                 st["peak"], b_peak, st["peak"] / float(max(1, b_peak))))


if __name__ == "__main__":
    main()
