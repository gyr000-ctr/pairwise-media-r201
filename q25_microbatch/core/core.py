
"""微批损失归并（现象：微批大小越不齐，结果离整批口径越远）。"""


def combine(samples, groups):
    """samples[i] 是第 i 个样本的逐 token 损失，groups 是微批划分（下标列表的列表）。

    返回整批口径的损失（按 token 数平均）；一个 token 都没有时抛 ValueError。
    """
    raise NotImplementedError
