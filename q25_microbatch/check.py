
"""公开检查：只验口径一致性与两条预算（误差、额外分配），不含任何实现。\n\n验收侧会用更多种子与更大规模再跑一遍（仓库里看不到那部分构造）。\n"""
import sys

import cases
import core

TOL = 1e-12


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def rel(a, b):
    return abs(a - b) / max(1e-300, abs(b))


def main():
    for name in ("flat", "ragged", "skew"):
        c = cases.mb_case(name)
        core.reset_stats()
        got = core.combine(c["samples"], c["groups"])
        st = core.stats()
        if rel(got, c["truth"]) > TOL:
            fail("case=%s 与整批口径的相对误差 %.3e，超过 1e-12"
                 % (name, rel(got, c["truth"])))
        if st["extra"] > 16:
            fail("case=%s 额外分配了 %d 个槽位，超过 16" % (name, st["extra"]))
        for key in ("single", "per_sample"):
            if rel(core.combine(c["samples"], c[key]), got) > TOL:
                fail("case=%s 换成 %s 拆分后结果变了" % (name, key))
        if name == "flat":
            dup = [list(g) for g in c["groups"]]
            dup[1].append(dup[1][0])
            doubled = core.combine(c["samples"], dup)
            extra = c["samples"][dup[1][0]]
            flat = [v for s in c["samples"] for v in s] + extra
            if rel(doubled, sum(flat) / len(flat)) > TOL:
                fail("把一个样本重复计入后没有按 token 数加权")
    try:
        core.combine([[]], [[]])
        fail("没有 token 时应当报错")
    except ValueError:
        pass
    import bench
    bench.main()
    print("OK microbatch")
    sys.exit(0)


if __name__ == "__main__":
    main()
