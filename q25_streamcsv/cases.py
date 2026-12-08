
"""输入生成：按种子造 CSV 文本并给出多种切分方式（含未公开的构造参数）。"""
import random

_ALPHA = "0123456789abcxyz "
_EXTRA = ["a", "b,c", 'q"q', "", "x y", '"']


def _rows(seed, rows, maxlen, quoted_p):
    rnd = random.Random(seed)
    values, lines = [], []
    for _ in range(rows):
        nf = rnd.randint(1, 5)
        vals, rendered = [], []
        for _ in range(nf):
            k = rnd.randint(0, maxlen)
            body = "".join(rnd.choice(_ALPHA) for _ in range(k))
            if rnd.random() < quoted_p:
                body = body + rnd.choice(_EXTRA)
                vals.append(body)
                rendered.append('"' + body.replace('"', '""') + '"')
            else:
                vals.append(body)
                rendered.append(body)
        values.append(vals)
        line = ",".join(rendered)
        if not line:
            vals[0] = "0"
            rendered[0] = "0"
            line = "0"
        lines.append(line)
    return values, lines


def _split(data, rnd, upper):
    parts, i, n = [], 0, len(data)
    while i < n:
        j = min(n, i + rnd.randint(1, upper))
        parts.append(data[i:j])
        i = j
    return parts


def csv_case(name="mixed", seed=3):
    cfg = {"small": (60, 10, 0.15), "quoted": (140, 26, 0.65), "wide": (90, 38, 0.45)}
    rows, maxlen, quoted_p = cfg[name]
    rnd = random.Random(seed + 101 * len(name))
    values, lines = _rows(seed, rows, maxlen, quoted_p)
    data = ("\r\n".join(lines) + "\r\n").encode("utf-8")
    chunks = {"whole": [data],
              "tiny": _split(data, rnd, 6),
              "mixed": _split(data, rnd, 57)}
    if len(data) < 4000:
        chunks["bytes"] = [data[i:i + 1] for i in range(len(data))]
    return {"data": data, "chunks": chunks, "rows": values,
            "longest": max(len(x) for x in lines)}
