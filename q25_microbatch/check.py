
"""公开检查：只验口径一致性与两条预算（相对误差、单遍与峰值缓冲），不含参考实现。

峰值缓冲预算 = 常数底噪 + 每个 token 16 字节 * 单个微批的 token 数。
攒全批再算的实现会先把整批摊平成一份缓冲，必然顶穿这一项。
"""
import sys
import tracemalloc

import cases
import core

TOL = 1e-12
CAP_BASE = 1024      # 解释器与迭代器对象的固定底噪
CAP_PER_TOKEN = 16   # 缓冲里每个 token 折合的字节数


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def rel(a, b):
    return abs(a - b) / max(1e-300, abs(b))


def cap_of(max_mb):
    return CAP_BASE + CAP_PER_TOKEN * max_mb


def measured(samples, groups):
    samples.reset_pulls()
    before = tracemalloc.get_traced_memory()[0]
    tracemalloc.reset_peak()
    got = core.combine(samples, groups)
    cur, peak = tracemalloc.get_traced_memory()
    return got, samples.pulls, peak - before


def main():
    tracemalloc.start()
    try:
        # 两条目标一起验：1/3/8/32 四档、四档交错、长度不齐的微批都要过
        for name in ("sz1", "sz3", "sz8", "sz32", "szmix", "ragged"):
            c = cases.mb_case(name)
            got, pulls, peak = measured(c["samples"], c["groups"])
            if rel(got, c["truth"]) > TOL:
                fail("case=%s 与整批口径的相对误差 %.3e，超过 1e-12"
                     % (name, rel(got, c["truth"])))
            if pulls > c["tokens"]:
                fail("case=%s 取走了 %d 个 token，超过总数 %d（应单遍读完）"
                     % (name, pulls, c["tokens"]))
            if peak > cap_of(c["max_mb"]):
                fail("case=%s 峰值缓冲 %d 字节，超过单微批 %d 个 token 对应的预算 %d 字节"
                     % (name, peak, c["max_mb"], cap_of(c["max_mb"])))

        # 拆分方式不影响口径：整批一组、一样本一组
        for name in ("sz8", "ragged"):
            c = cases.mb_case(name)
            base = core.combine(c["samples"], c["groups"])
            for key in ("per_sample", "single"):
                if rel(core.combine(c["samples"], c[key]), base) > TOL:
                    fail("case=%s 换成 %s 拆分后结果变了" % (name, key))

        # 按 token 数加权：把一个样本重复计入，就必须真的多算它的 token
        c = cases.mb_case("sz8")
        dup = [list(g) for g in c["groups"]]
        dup[1].append(dup[1][0])
        doubled = core.combine(c["samples"], dup)
        flat = []
        for g in dup:
            for i in g:
                flat.extend(list(c["samples"][i]))
        want = sum(flat) / len(flat)
        if rel(doubled, want) > TOL:
            fail("把一个样本重复计入后没有按 token 数加权")
    finally:
        tracemalloc.stop()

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
