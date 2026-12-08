//! 去重保序：现状实现（整份拷贝 + 逐元素线性查找）与待优化的入口。

use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;

// ---- 峰值内存观测：记录本线程的分配峰值，测试与基准脚本共用 ----

thread_local! {
    static LIVE: Cell<isize> = const { Cell::new(0) };
    static PEAK: Cell<isize> = const { Cell::new(0) };
}

pub struct Tracker;

unsafe impl GlobalAlloc for Tracker {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let p = System.alloc(layout);
        if !p.is_null() {
            bump(layout.size() as isize);
        }
        p
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout);
        shrink(layout.size() as isize);
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        let p = System.realloc(ptr, layout, new_size);
        if !p.is_null() {
            bump(new_size as isize - layout.size() as isize);
        }
        p
    }
}

fn bump(d: isize) {
    let _ = LIVE.try_with(|live| {
        let n = live.get() + d;
        live.set(n);
        let _ = PEAK.try_with(|peak| {
            if n > peak.get() {
                peak.set(n);
            }
        });
    });
}

fn shrink(d: isize) {
    let _ = LIVE.try_with(|live| live.set(live.get() - d));
}

#[global_allocator]
static GLOBAL: Tracker = Tracker;

/// 在闭包执行期间记录本线程的分配峰值，返回 (结果, 相对开始时的额外峰值字节数)。
pub fn measure<R>(f: impl FnOnce() -> R) -> (R, usize) {
    let base = LIVE.with(|c| c.get());
    PEAK.with(|p| p.set(base));
    let r = f();
    let peak = PEAK.with(|p| p.get());
    (r, (peak - base).max(0) as usize)
}

// ---- 现状实现：先整份拷一份输入，再对每个元素线性扫描已确认的前缀 ----

pub fn baseline(seq: &[i64]) -> Vec<i64> {
    let items: Vec<i64> = seq.to_vec();
    let mut out: Vec<i64> = Vec::new();
    for &x in &items {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

// ---- 优化实现：单趟扫描 + 开放寻址哈希表，不拷贝输入 ----
//
// 表布局参考 SwissTable：每槽 1 字节控制位（7 位哈希指纹，0..127），
// 0x80 为空槽哨兵；值单独存放在等长的 i64 槽位数组里。
// 容量恒为 2 的幂，三角探测（步长 1,2,3,...）在 2^k 个槽位上可遍历全部槽位，
// 负载因子控制在 7/8 以内，保证总有空槽、探测序列不会死循环。

const EMPTY: u8 = 0x80;

/// splitmix64 收尾混合：对聚集的小整数输入也能给出充分扩散的哈希。
#[inline]
fn hash_i64(x: i64) -> u64 {
    let mut z = (x as u64).wrapping_mul(0x517cc1b727220a95);
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}

struct Seen {
    ctrl: Vec<u8>,
    slots: Vec<i64>,
    cap: usize,
    mask: usize,
    len: usize,
}

impl Seen {
    fn new() -> Self {
        const INIT_CAP: usize = 64;
        Self {
            ctrl: vec![EMPTY; INIT_CAP],
            // 槽位先零初始化；仅在控制位被写成非 EMPTY 后才会被读取，
            // 读取前必有一次同位置写入，零值永远不会被当成有效数据观察到。
            slots: vec![0i64; INIT_CAP],
            cap: INIT_CAP,
            mask: INIT_CAP - 1,
            len: 0,
        }
    }

    /// 插入一个值。返回 true 表示首次出现（调用方应把它追加进结果序列），
    /// 返回 false 表示此前已存在。
    #[inline]
    fn insert(&mut self, x: i64) -> bool {
        let h = hash_i64(x);
        let h7 = (h >> 57) as u8 & 0x7f; // 0..=127，绝不会与 EMPTY 混淆
        let mut idx = h as usize & self.mask;
        let mut step = 0usize;
        loop {
            let c = self.ctrl[idx];
            if c == EMPTY {
                self.ctrl[idx] = h7;
                self.slots[idx] = x;
                self.len += 1;
                if self.len * 8 >= self.cap * 7 {
                    self.grow();
                }
                return true;
            }
            if c == h7 && self.slots[idx] == x {
                return false;
            }
            step += 1;
            idx = (idx + step) & self.mask;
        }
    }

    #[inline(never)]
    fn grow(&mut self) {
        let new_cap = self.cap * 2;
        let mut new_ctrl = vec![EMPTY; new_cap];
        let mut new_slots = vec![0i64; new_cap];
        let new_mask = new_cap - 1;

        for i in 0..self.cap {
            let c = self.ctrl[i];
            if c == EMPTY {
                continue;
            }
            let v = self.slots[i];
            let mut idx = (hash_i64(v) as usize) & new_mask;
            let mut step = 0usize;
            while new_ctrl[idx] != EMPTY {
                step += 1;
                idx = (idx + step) & new_mask;
            }
            new_ctrl[idx] = c;
            new_slots[idx] = v;
        }

        self.ctrl = new_ctrl;
        self.slots = new_slots;
        self.cap = new_cap;
        self.mask = new_mask;
    }
}

/// 返回去重后的序列，保留每个值第一次出现的相对顺序。
pub fn dedup(seq: &[i64]) -> Vec<i64> {
    let mut out: Vec<i64> = Vec::new();
    if seq.is_empty() {
        return out;
    }
    let mut seen = Seen::new();
    for &x in seq {
        // 仅在首次出现时按输入顺序追加，输出与 baseline 逐元素一致。
        if seen.insert(x) {
            out.push(x);
        }
    }
    out
}
