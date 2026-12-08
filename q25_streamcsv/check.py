
"""公开检查：只验切分等价性、行内容与两条预算，不含任何实现。\n\n验收侧会用更多种子与更大规模再跑一遍（仓库里看不到那部分构造）。\n"""
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main():
    for name in ("small", "quoted", "wide"):
        c = cases.csv_case(name)
        core.reset_stats()
        whole = core.feed([c["data"]])
        st = core.stats()
        if whole != c["rows"]:
            fail("case=%s 整块喂入的行或字段与生成输入不一致" % name)
        if st["bytes"] != len(c["data"]):
            fail("case=%s 统计到的输入字节数不对" % name)
        for key in sorted(c["chunks"]):
            if core.feed(c["chunks"][key]) != whole:
                fail("case=%s 按 %s 切分的结果与整块不一致" % (name, key))
        for key in sorted(c["chunks"]):
            core.reset_stats()
            core.feed(c["chunks"][key])
            st = core.stats()
            ratio = st["scanned"] / float(max(1, st["bytes"]))
            if ratio > 1.5:
                fail("case=%s/%s 每字节平均处理 %.3f 次，超过 1.5 次"
                     % (name, key, ratio))
            if st["peak"] > 1.5 * c["longest"]:
                fail("case=%s/%s 峰值缓冲 %d，超过最长行 %d 的 1.5 倍"
                     % (name, key, st["peak"], c["longest"]))
    core.reset_stats()
    if core.feed([]) != []:
        fail("空输入应得到空结果")
    import bench
    bench.main()
    print("OK streamcsv")
    sys.exit(0)


if __name__ == "__main__":
    main()
