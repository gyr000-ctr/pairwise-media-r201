
"""输入生成：按种子造带重复的列表（含未公开的重复率与规模参数）。"""
import random


def dedup_case(name="mixed", seed=9):
    cfg = {"short": (900, 90, 0.82), "mixed": (1400, 120, 0.82), "skew": (2600, 120, 0.86)}
    n, k, dup_p = cfg[name]
    rnd = random.Random(seed + 13 * len(name))
    pool = [rnd.randrange(-10 ** 6, 10 ** 6) for _ in range(k)]
    seq = []
    for _ in range(n):
        if rnd.random() < dup_p:
            seq.append(rnd.choice(pool))
        else:
            seq.append(rnd.randrange(-10 ** 6, 10 ** 6))
    seen = set()
    expect = []
    for x in seq:
        if x not in seen:
            seen.add(x)
            expect.append(x)
    return {"seq": seq, "expect": expect, "count": n, "uniq": len(expect)}
