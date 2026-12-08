"""微批损失归并（现象：微批大小越不齐，结果离整批口径越远）。

问题根因：把每个微批各自平均后**等权**再平均，隐含假设每块 token 数相同；
块越小、块间长度越不齐，等权平均与整批口径的偏离就越大。

修复要点：
1. 按 token 数加权：整批口径 = Σ_g(n_g·mean_g) / Σ_g n_g，
   等价于把每个微批的 token 和与 token 数分别累加后统一相除；
2. 全程流式：逐微批、逐样本顺序读 token，不摊平整批，也不重复遍历样本，
   峰值缓冲与单微批长度同阶；
3. 累加用 Neumaier 补偿求和，消除分块顺序带来的舍入差异，
   使任意拆分方式的结果都与整批口径一致到机器精度（远小于 1e-12）。
"""


def _sum_tokens(it):
    """对一份 token 流做 Neumaier 补偿求和，返回 (和, token 数)。

    只顺序消费迭代器，不缓存任何 token，也不调用 len 之外的随机访问。
    """
    s = 0.0   # 已累计的主和
    c = 0.0   # 补偿项（保存舍入损失）
    n = 0
    for x in it:
        n += 1
        t = s + x
        if abs(s) >= abs(x):
            c += (s - t) + x
        else:
            c += (x - t) + s
        s = t
    return s + c, n


def _add(total, comp, x):
    """把 x 以补偿方式并入全局累加器。"""
    t = total + x
    if abs(total) >= abs(x):
        comp += (total - t) + x
    else:
        comp += (x - t) + total
    return t, comp


def combine(samples, groups):
    """samples[i] 是第 i 个样本的逐 token 损失，groups 是微批划分（下标列表的列表）。

    返回整批口径的损失（按 token 数平均）；一个 token 都没有时抛 ValueError。
    """
    total = 0.0
    comp = 0.0
    count = 0

    for group in groups:
        # 单个微批内部：token 和与 token 数分开累计（均值只按本块 token 数加权）
        gsum = 0.0
        gcomp = 0.0
        gcount = 0
        for i in group:
            part, m = _sum_tokens(samples[i])
            gsum, gcomp = _add(gsum, gcomp, part)
            gcount += m
        if gcount == 0:
            continue  # 空微批不参与平均
        total, comp = _add(total, comp, gsum + gcomp)
        count += gcount

    if count == 0:
        raise ValueError("no tokens to average")
    return (total + comp) / count
