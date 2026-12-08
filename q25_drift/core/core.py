"""在线均值/方差：首元素平移 + 双精度补偿的 Welford 单遍算法。

思路：
- 以首元素 x0 为偏移，对 y = x - x0 做统计。序列聚集在大常数附近时
  x 与 x0 同量级，由 Sterbenz 引理该减法几乎无舍入，大偏移被精确消去，
  方差对整体平移天然不变。
- 均值用 Welford 增量更新，累加以 TwoSum 无误差变换存成 double-double
  (m_hi, m_lo)，每步舍入被完整回收，末态均值误差 ~O(eps)，与 n 无关。
- 二阶中心矩 m2 的累加带 Kahan 补偿。
- 常驻状态固定 6 个槽位：n, x0, m_hi, m_lo, m2, m2_c，不随 n 增长。
"""

_STATS = {"passes": 0, "peak": 0}

# 常驻状态槽位数：n, x0, m_hi, m_lo, m2, m2_c
_STATE_SLOTS = 6


def reset_stats():
    _STATS["passes"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def _two_sum(a, b):
    """Knuth TwoSum：s = a + b 的舍入结果，e 为精确误差，a + b == s + e。"""
    s = a + b
    bp = s - a
    e = (a - (s - bp)) + (b - bp)
    return s, e


def summary(values):
    """顺序读一遍 values，返回 (均值, 方差)。

    方差用总体口径（除以元素个数）；序列为空时抛 ValueError。
    """
    it = iter(values)
    try:
        first = next(it)
    except StopIteration:
        raise ValueError("空序列没有均值和方差")

    _STATS["passes"] += 1
    if _STATS["peak"] < _STATE_SLOTS:
        _STATS["peak"] = _STATE_SLOTS

    x0 = float(first)  # 偏移量：消去大常数，y = x - x0 几乎精确
    n = 1              # 元素个数
    m_hi = 0.0         # 平移后序列在线均值的高位
    m_lo = 0.0         # 均值的低位（TwoSum 回收的舍入）
    m2 = 0.0           # 平移后序列的在线二阶中心矩累计
    m2_c = 0.0         # m2 累加的 Kahan 补偿

    for v in it:
        n += 1
        y = float(v) - x0
        delta = (y - m_hi) - m_lo
        # double-double: mean += delta / n
        s, e = _two_sum(m_hi, delta / n)
        m_hi, m_lo = _two_sum(s, m_lo + e)
        # Kahan: m2 += delta * (y - mean)，mean 已更新
        u = delta * (y - m_hi) - m2_c
        t = m2 + u
        m2_c = (t - m2) - u
        m2 = t

    var = m2 / n if m2 > 0.0 else 0.0
    return (x0 + m_hi) + m_lo, var
