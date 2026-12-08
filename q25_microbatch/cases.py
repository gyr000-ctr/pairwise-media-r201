
"""输入生成：微批划分 + 整批口径的真值（含未公开的划分参数）。"""
import math
import random


def mb_case(name="mixed", seed=13):
    cfg = {
        "flat": ([48, 48, 48, 48, 48, 48], [[0, 1], [2, 3], [4, 5]]),
        "ragged": ([5, 61, 2, 44, 8, 33, 1, 27, 19], [[0, 1], [2], [3, 4, 5, 6], [7, 8]]),
        "skew": ([1, 300, 300, 280, 5], [[0], [1, 2, 3, 4]]),
    }
    lens, groups = cfg[name]
    rnd = random.Random(seed + 7 * len(name))
    samples = [[rnd.uniform(0.05, 3.0) for _ in range(L)] for L in lens]
    flat = [v for s in samples for v in s]
    truth = math.fsum(flat) / len(flat)
    return {"samples": samples, "groups": [list(g) for g in groups],
            "truth": truth, "tokens": len(flat),
            "per_sample": [[i] for i in range(len(samples))],
            "single": [list(range(len(samples)))]}
