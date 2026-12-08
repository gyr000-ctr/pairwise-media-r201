
"""流式 CSV 行解析（逐字节状态机，任意切块下结果一致）。

约定：字段之间用逗号分隔，行用换行（LF）或回车换行（CRLF）结束；字段可以
用双引号包裹，引号内的双引号写成两个；最后一行的行尾符可缺省。
引号内的逗号、换行都按字面内容处理。
"""

_STATS = {"scanned": 0, "bytes": 0, "peak": 0}


def reset_stats():
    _STATS["scanned"] = 0
    _STATS["bytes"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


# 状态机状态（全部是模块级整数常量）
_S_FIELD = 0      # 字段起始（尚未读到内容）
_S_PLAIN = 1      # 非引号字段内部
_S_QUOTED = 2     # 引号字段内部
_S_QSEEN = 3      # 引号字段内部刚读到一个引号（可能是转义或结束引号）
_S_AFTER = 4      # 引号字段结束后、分隔符之前


def feed(chunks):
    """按顺序喂入字节块，返回解析出的行（每行是字段字符串组成的列表）。

    每个输入字节只被扫描一次；解析状态跨块保存，因此结果与切块方式无关。
    峰值缓冲只保留「当前行」尚未交付的内容，不随整段输入增长。
    """
    rows = []
    fields = []          # 当前行已完成的字段
    buf = bytearray()    # 当前字段的原始字节
    state = _S_FIELD
    cr_pending = False   # 上一个字符是行尾 CR，可能紧跟 LF
    line_started = False # 当前行已有任何内容（逗号也算）
    line_mem = 0         # 当前行已收拢的字段字节数（用于峰值统计）
    peak = 0
    scanned = 0
    total = 0

    for chunk in chunks:
        if not chunk:
            continue
        n = len(chunk)
        total += n
        scanned += n
        i = 0
        while i < n:
            b = chunk[i]
            i += 1

            # CRLF 中的 LF：上一字节是行尾 CR，直接吞掉
            if cr_pending:
                cr_pending = False
                if b == 0x0A:  # '\n'
                    continue

            if state == _S_QUOTED:
                if b == 0x22:            # '"'
                    state = _S_QSEEN
                else:
                    buf.append(b)
                    line_mem += 1
                    if line_mem > peak:
                        peak = line_mem
                continue

            if state == _S_QSEEN:
                if b == 0x22:            # '""' -> 一个字面引号
                    buf.append(0x22)
                    line_mem += 1
                    if line_mem > peak:
                        peak = line_mem
                    state = _S_QUOTED
                    continue
                # 结束引号；当前字节按字段外规则重新处理
                state = _S_AFTER

            # 以下处理「字段外」的字节（_S_FIELD / _S_PLAIN / _S_AFTER）
            if b == 0x2C:                # ','
                _end_field(fields, buf)
                if not line_started:
                    line_started = True
                buf = bytearray()
                state = _S_FIELD
                continue

            if b == 0x0A or b == 0x0D:   # '\n' / '\r'
                if line_started:
                    _end_field(fields, buf)
                    rows.append(fields)
                    fields = []
                    buf = bytearray()
                    line_mem = 0
                line_started = False
                state = _S_FIELD
                if b == 0x0D:
                    cr_pending = True
                continue

            if state == _S_FIELD:
                if b == 0x22:            # 字段以引号开始
                    state = _S_QUOTED
                else:
                    buf.append(b)
                    state = _S_PLAIN
                line_started = True
                line_mem += 1
                if line_mem > peak:
                    peak = line_mem
                continue

            # _S_PLAIN / _S_AFTER：普通内容（含引号字段后紧随的多余字符）
            buf.append(b)
            line_mem += 1
            if line_mem > peak:
                peak = line_mem
            line_started = True
            state = _S_PLAIN

    # 输入结束：把未完成的行交付掉（行尾 CR 已在上面交付过，cr_pending 无残留行）
    if state != _S_FIELD or fields or buf or line_started:
        _end_field(fields, buf)
        rows.append(fields)
        fields = []
        line_mem = 0

    _STATS["scanned"] += scanned
    _STATS["bytes"] += total
    if peak > _STATS["peak"]:
        _STATS["peak"] = peak
    return rows


def _end_field(fields, buf):
    # 引号字段内的 `""` 已在字节层面还原成单个 `"`，这里直接解码即可
    fields.append(buf.decode("utf-8"))
