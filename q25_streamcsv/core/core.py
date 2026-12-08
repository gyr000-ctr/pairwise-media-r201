
"""流式 CSV 行解析（现象：同一份文本按不同粒度切块喂入，结果对不上）。"""

_STATS = {"scanned": 0, "bytes": 0, "peak": 0}


def reset_stats():
    _STATS["scanned"] = 0
    _STATS["bytes"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def feed(chunks):
    """按顺序喂入字节块，返回解析出的行（每行是字段字符串组成的列表）。

    约定：字段之间用逗号分隔，行用换行或回车换行结束；字段可以用双引号
    包裹，引号内的双引号写成两个；最后一行的行尾符可缺省。
    """
    raise NotImplementedError
