
"""输入生成：四档微批划分 + 整批口径真值（含未公开的划分参数）。"""
import math
import random


class _Meter(object):
    def __init__(self):
        self.pulls = 0


class _Tokens(object):
    """第 i 个样本的逐 token 损失：只能顺序读，每取走一个 token 记一次。"""

    def __init__(self, vals, meter):
        self._v = vals
        self._m = meter

    def __iter__(self):
        for v in self._v:
            self._m.pulls += 1
            yield v

    def __len__(self):
        return len(self._v)


class Samples(object):
    """样本表：按样本下标取用；pulls 记录一共被取走了多少个 token。"""

    def __init__(self, vals):
        self._meter = _Meter()
        self._s = [_Tokens(v, self._meter) for v in vals]

    def __len__(self):
        return len(self._s)

    def __getitem__(self, i):
        return self._s[i]

    @property
    def pulls(self):
        return self._meter.pulls

    def reset_pulls(self):
        self._meter.pulls = 0


def _layout(name):
    if name == "sz1":
        return [1] * 200, [[i] for i in range(200)]
    if name == "sz3":
        return [3] * 80, [[i] for i in range(80)]
    if name == "sz8":
        return [8] * 40, [[i] for i in range(40)]
    if name == "sz32":
        return [32] * 16, [[i] for i in range(16)]
    if name == "szmix":
        lens, groups, i = [], [], 0
        for _ in range(30):
            for L in (1, 3, 8, 32):
                lens.append(L)
                groups.append([i])
                i += 1
        return lens, groups
    if name == "ragged":
        pats = [(5, 3), (1, 7), (2, 6), (4, 4), (8,), (3, 3, 2), (1, 1, 6), (2, 2, 2, 2)]
        lens, groups, i = [], [], 0
        for _ in range(5):
            for pat in pats:
                g = []
                for L in pat:
                    lens.append(L)
                    g.append(i)
                    i += 1
                groups.append(g)
        return lens, groups
    raise ValueError(name)


def mb_case(name="sz8", seed=13):
    lens, groups = _layout(name)
    rnd = random.Random(seed + 131 * len(name))
    vals = [[rnd.uniform(0.05, 3.0) for _ in range(L)] for L in lens]
    flat = [v for row in vals for v in row]
    return {"samples": Samples(vals), "groups": groups,
            "truth": math.fsum(flat) / len(flat), "tokens": len(flat),
            "max_mb": max(sum(lens[i] for i in g) for g in groups),
            "per_sample": [[i] for i in range(len(lens))],
            "single": [list(range(len(lens)))]}
