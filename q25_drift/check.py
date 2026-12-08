
"""公开检查：只验末态误差、遍数与常驻状态预算，不含任何实现。\n\n验收侧会用更多种子与更大规模再跑一遍（仓库里看不到那部分构造）。\n"""
import sys
import tracemalloc

import cases
import core

TOL = 1e-12


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main():
    alloc = {}
    for name in ("short", "long", "big"):
        c = cases.drift_case(name)
        it = cases.Counted(c["values"])
        core.reset_stats()
        tracemalloc.start()
        mean, var = core.summary(it)
        peak_alloc = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        alloc[name] = peak_alloc
        st = core.stats()
        if it.pulls != c["count"]:
            fail("case=%s 一共取走了 %d 个元素，应为 %d" % (name, it.pulls, c["count"]))
        if st["passes"] != 1:
            fail("case=%s 报告的序列遍数是 %d，应为 1" % (name, st["passes"]))
        if st["peak"] > 8:
            fail("case=%s 常驻状态 %d 个槽位，超过 8" % (name, st["peak"]))
        if abs(mean - c["mean"]) > TOL * abs(c["mean"]):
            fail("case=%s 均值的相对误差 %.3e，超过 1e-12"
                 % (name, abs(mean - c["mean"]) / abs(c["mean"])))
        if abs(var - c["var"]) > TOL * abs(c["var"]):
            fail("case=%s 方差的相对误差 %.3e，超过 1e-12"
                 % (name, abs(var - c["var"]) / abs(c["var"])))
    if alloc["big"] > alloc["short"] + 16384:
        fail("常驻状态随序列长度增长：短序列峰值 %d 字节，长序列峰值 %d 字节"
             % (alloc["short"], alloc["big"]))
    c = cases.drift_case("short")
    k = 1234.5
    m1, v1 = core.summary(iter(c["values"]))
    m2, v2 = core.summary(iter([x + k for x in c["values"]]))
    if abs(v1 - v2) > 1e-9 * abs(v1):
        fail("整体平移后的方差变了")
    if abs((m2 - m1) - k) > 1e-9 * abs(k):
        fail("整体平移后的均值没有同步平移")
    m3, v3 = core.summary(iter([7.5] * 50))
    if abs(m3 - 7.5) > 1e-12 or abs(v3) > 1e-12:
        fail("常数序列的方差应当是 0")
    import bench
    bench.main()
    print("OK drift")
    sys.exit(0)


if __name__ == "__main__":
    main()
