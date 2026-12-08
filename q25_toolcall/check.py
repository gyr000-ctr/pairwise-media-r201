
"""公开检查：只验切分等价性、对象内容与两条预算，不含任何实现。\n\n验收侧会用更多种子与更大规模再跑一遍（仓库里看不到那部分构造）。\n"""
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main():
    for name in ("mixed", "burst", "tiny"):
        c = cases.tool_case(name)
        core.reset_stats()
        whole = core.scan([c["data"]])
        if whole != c["objs"]:
            fail("case=%s 整块喂入解析出的对象不对" % name)
        if core.stats()["bytes"] != len(c["data"]):
            fail("case=%s 统计到的字节数不对" % name)
        for key in sorted(c["chunks"]):
            if core.scan(c["chunks"][key]) != whole:
                fail("case=%s 按 %s 切分的结果与整块不一致" % (name, key))
        for key in sorted(c["chunks"]):
            chunks = c["chunks"][key]
            core.reset_stats()
            core.scan(chunks)
            st = core.stats()
            if st["rescan"] > 12 * len(chunks):
                fail("case=%s/%s 重扫了 %d 字节，平均每块超过 12 字节（块数 %d）"
                     % (name, key, st["rescan"], len(chunks)))
            if st["peak"] > 1.6 * c["longest"]:
                fail("case=%s/%s 峰值缓冲 %d，超过单个调用体量 %d 的 1.6 倍"
                     % (name, key, st["peak"], c["longest"]))
        if core.scan([c["plain"]]) != []:
            fail("case=%s 纯文本流不该解析出对象" % name)
    import bench
    bench.main()
    print("OK streamtoolcall")
    sys.exit(0)


if __name__ == "__main__":
    main()
