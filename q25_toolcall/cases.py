
"""输入生成：工具调用事件流 + 多种切分（含未公开的构造参数）。"""
import json
import random

_WORDS = ["read", "write", "grep", "shell", "list", "patch", "search"]


def _objs(rnd, n):
    out = []
    for i in range(n):
        note = "".join(rnd.choice('abcXYZ 0123,:"{}[]') for _ in range(rnd.randint(0, 160)))
        out.append({"name": rnd.choice(_WORDS), "id": i, "ok": rnd.random() < 0.5,
                    "args": {"path": "/tmp/f%d" % i,
                             "n": rnd.randint(-999, 9999),
                             "note": note}})
    return out


def _split(data, rnd, upper):
    parts, i, n = [], 0, len(data)
    while i < n:
        j = min(n, i + rnd.randint(1, upper))
        parts.append(data[i:j])
        i = j
    return parts


def tool_case(name="mixed", seed=5):
    cfg = {"mixed": (6, 1), "burst": (4, 2), "tiny": (2, 1)}
    nobj, filler = cfg[name]
    rnd = random.Random(seed + 37 * len(name))
    objs = _objs(rnd, nobj)
    parts = []
    for i, o in enumerate(objs):
        parts.append("\n先看一眼这一步的调用参数 ……\n<call>")
        parts.append(json.dumps(o, ensure_ascii=False, separators=(",", ":")))
        parts.append("</call>\n")
        if filler and i == 0:
            parts.append("（中间还有一段与调用无关的说明文字，没有标记）\n")
    data = "".join(parts).encode("utf-8")
    longest = max(len(json.dumps(o, ensure_ascii=False, separators=(",", ":"))) for o in objs)
    chunks = {"whole": [data],
              "tiny": _split(data, rnd, 3),
              "mixed": _split(data, rnd, 17),
              "burst": _split(data, rnd, len(data) // 2 + 1)}
    return {"data": data, "objs": objs, "longest": longest, "chunks": chunks,
            "plain": "这里只有一段说明文字，一个调用也没有。\n".encode("utf-8")}
