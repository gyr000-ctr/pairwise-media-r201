
"""工具调用事件流的流式解析（现象：分块位置一变，解析出的对象个数就跟着变）。"""

_STATS = {"rescan": 0, "peak": 0, "bytes": 0}


def reset_stats():
    _STATS["rescan"] = 0
    _STATS["peak"] = 0
    _STATS["bytes"] = 0


def stats():
    return dict(_STATS)


def scan(chunks):
    """按顺序喂入字节块，返回流里出现过的调用对象（字典列表，按出现顺序）。

    约定：一个调用由 <call> 与 </call> 两个标记包裹，中间是一个 JSON 对象；
    标记之外的任何文字都当普通文本忽略。
    """
    raise NotImplementedError
