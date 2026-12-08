
"""列表去重保序（现象：列表一长就卡死，内存还跟着长度涨）。"""

_STATS = {"probe": 0, "peak": 0}


def reset_stats():
    _STATS["probe"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def dedup(seq):
    """返回去重后的元素列表，保留每个元素第一次出现的相对顺序。"""
    raise NotImplementedError
