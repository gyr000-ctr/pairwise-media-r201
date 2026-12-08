
"""输入生成：长序列 + 高精度真值（含未公开的偏移量与长度参数）。"""
import decimal
import random

_CTX = decimal.Context(prec=60)


class Counted(object):
    """只允许顺序读一次的序列包装，记录被取走的元素个数。"""

    def __init__(self, values):
        self._values = values
        self.pulls = 0
        self.iters = 0

    def __iter__(self):
        self.iters += 1
        if self.iters > 1:
            raise RuntimeError("这个序列只允许顺序读一次")
        for v in self._values:
            self.pulls += 1
            yield v


def _truth(values):
    with decimal.localcontext(_CTX):
        n = decimal.Decimal(len(values))
        total = decimal.Decimal(0)
        for v in values:
            total += decimal.Decimal(v)
        mean = total / n
        sq = decimal.Decimal(0)
        for v in values:
            d = decimal.Decimal(v) - mean
            sq += d * d
        return float(mean), float(sq / n)


def drift_case(name="mixed", seed=21):
    cfg = {"short": (240, 1.0e4, 1.0), "long": (4000, 1.0e4, 1.0), "big": (5000, 3.0e4, 2.0)}
    n, shift, scale = cfg[name]
    rnd = random.Random(seed + 11 * len(name))
    values = [shift + rnd.uniform(-scale, scale) for _ in range(n)]
    mean, var = _truth(values)
    return {"values": values, "count": n, "mean": mean, "var": var}
