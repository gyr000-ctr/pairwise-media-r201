"""工具调用事件流的流式解析。

现象：分块位置一变，解析出的对象个数就跟着变——根因是把"找标记"当成了
整块操作，标记被块边界劈开时要么漏判要么重复判。

做法（单遍字节状态机，只有两个状态）：

* 文本态：用 ``bytes.find`` 跳到下一个 ``<``，其余字节扫过即弃，不回退；
* 调用态：把 ``<call>`` 与 ``</call>`` 之间的字节攒进调用缓冲，遇到完整
  闭合标记时一次性 ``json.loads``；
* 块尾若只凑出某个标记的真前缀（例如块尾正好是 ``</ca``），把这段前缀
  留在缓冲里等下一块接上再判。于是同一份字节流无论怎么切，状态机看到的
  标记序列完全相同，切分等价性由构造保证，而不是靠事后补救。

两条预算：

* 重扫：唯一会被看第二遍的字节是跨块留存的标记前缀，长度严格小于 7，
  因此平均每块重扫有硬上界；
* 峰值：块间留存 = 至多一个标记前缀 + 至多一个调用体，不随流总长增长，
  以单个调用体量为尺度有界。

UTF-8 续字节均 >= 0x80，不可能等于 ``<``(0x3C)，故按字节扫描不会在
多字节字符内部误判标记。
"""

import json

_OPEN = b"<call>"
_CLOSE = b"</call>"
# 块间留存的标记前缀最长为 max(len(OPEN), len(CLOSE)) - 1
_MAX_HOLD = max(len(_OPEN), len(_CLOSE)) - 1

_STATS = {"rescan": 0, "peak": 0, "bytes": 0}

__all__ = ["reset_stats", "stats", "scan"]


def reset_stats():
    _STATS["rescan"] = 0
    _STATS["peak"] = 0
    _STATS["bytes"] = 0


def stats():
    return dict(_STATS)


def _lcp(view, tag):
    """view 与 tag 的最长公共前缀长度。"""
    m = len(tag)
    if len(view) < m:
        m = len(view)
    k = 0
    while k < m and view[k] == tag[k]:
        k += 1
    return k


class _Parser:
    def __init__(self):
        self.buf = b""                 # 块间残留：空或某个标记的真前缀
        self.in_call = False
        self.jsonbuf = bytearray()     # 当前调用体内已确认的字节

    def _note_peak(self):
        held = len(self.buf) + len(self.jsonbuf)
        if held > _STATS["peak"]:
            _STATS["peak"] = held

    def feed(self, chunk):
        _STATS["bytes"] += len(chunk)
        buf = self.buf + chunk
        self.buf = b""
        n = len(buf)
        i = 0
        out = []
        while i < n:
            j = buf.find(b"<", i)
            if j < 0:
                if self.in_call:
                    self.jsonbuf += buf[i:n]
                i = n
                break
            if self.in_call:
                self.jsonbuf += buf[i:j]
            i = j
            view = memoryview(buf)[i:]
            lo = _lcp(view, _OPEN)
            lc = _lcp(view, _CLOSE)
            if self.in_call:
                if lc == len(_CLOSE):
                    # 完整闭合标记：一个调用结束
                    try:
                        out.append(json.loads(self.jsonbuf))
                    except ValueError:
                        # 内容不是合法 JSON 时跳过该对象；行为与切分方式无关
                        pass
                    self.jsonbuf = bytearray()
                    self.in_call = False
                    i += len(_CLOSE)
                elif lo == len(_OPEN):
                    # 调用体内出现完整开标记：按普通内容字节保留
                    self.jsonbuf += _OPEN
                    i += len(_OPEN)
                elif i + lo == n or i + lc == n:
                    # 块尾只凑出标记真前缀：留下，下一块接上再判
                    break
                else:
                    self.jsonbuf += b"<"
                    i += 1
            else:
                if lo == len(_OPEN):
                    self.in_call = True
                    i += len(_OPEN)
                elif lc == len(_CLOSE):
                    # 文本态里的孤立闭合标记：当普通文本整体跳过
                    i += len(_CLOSE)
                elif i + lo == n or i + lc == n:
                    break
                else:
                    # '<' 后字符与两个标记都不匹配：普通字符
                    i += 1
        if i < n:
            # 仅标记真前缀会被留存，长度有硬上界；这些字节下块要再看一遍
            _STATS["rescan"] += n - i
            self.buf = buf[i:n]
        self._note_peak()
        return out


def scan(chunks):
    """按顺序喂入字节块，返回流里出现过的调用对象（字典列表，按出现顺序）。

    约定：一个调用由 <call> 与 </call> 两个标记包裹，中间是一个 JSON 对象；
    标记之外的任何文字都当普通文本忽略。每次 scan 是一条独立的新流。
    """
    parser = _Parser()
    objs = []
    for chunk in chunks:
        objs.extend(parser.feed(chunk))
    return objs
