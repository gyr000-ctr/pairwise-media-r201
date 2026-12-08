
"""在线均值/方差（现象：序列越长，末态数值偏得越远）。"""

_STATS = {"passes": 0, "peak": 0}


def reset_stats():
    _STATS["passes"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def summary(values):
    """顺序读一遍 values，返回 (均值, 方差)。

    方差用总体口径（除以元素个数）；序列为空时抛 ValueError。
    """
    raise NotImplementedError
