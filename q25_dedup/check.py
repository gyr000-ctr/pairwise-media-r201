
"""公开检查：只验去重的性质与两条预算（速度、峰值），不含任何实现。\n\n验收侧会用更多种子与更大规模再跑一遍（仓库里看不到那部分构造）。\n"""
import sys
import time

import bench
import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main():
    if core.dedup([3, 1, 3, 2, 1, 2]) != [3, 1, 2]:
        fail("小样例的去重保序结果不对")
    if core.dedup([]) != []:
        fail("空输入应得到空结果")
    for name in ("short", "mixed", "skew"):
        c = cases.dedup_case(name)
        got = core.dedup(c["seq"])
        if got != c["expect"]:
            fail("case=%s 去重保序的结果与期望不一致" % name)
        if len(set(got)) != len(got):
            fail("case=%s 结果里仍然有重复值" % name)
    for name in ("mixed", "skew"):
        c = cases.dedup_case(name)
        t0 = time.perf_counter()
        want, b_probe, b_peak = bench.baseline(c["seq"])
        tb = time.perf_counter() - t0
        core.reset_stats()
        t0 = time.perf_counter()
        got = core.dedup(c["seq"])
        tc = time.perf_counter() - t0
        st = core.stats()
        if got != want:
            fail("case=%s 结果与现状实现不一致" % name)
        if st["probe"] * 8 > b_probe:
            fail("case=%s 比较次数只快了 %.1f 倍，未到 8 倍"
                 % (name, b_probe / float(max(1, st["probe"]))))
        if tc * 8 > max(tb, 1e-3):
            fail("case=%s 实测耗时只快了 %.1f 倍，未到 8 倍"
                 % (name, tb / max(tc, 1e-9)))
        if st["peak"] * 10 > 6 * b_peak:
            fail("case=%s 峰值 %d，超过现状 %d 的 60%%"
                 % (name, st["peak"], b_peak))
    bench.main()
    print("OK dedup")
    sys.exit(0)


if __name__ == "__main__":
    main()
