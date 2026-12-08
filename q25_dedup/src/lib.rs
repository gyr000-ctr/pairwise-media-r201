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

// ---- 待实现 ----

/// 返回去重后的序列，保留每个值第一次出现的相对顺序。
pub fn dedup(seq: &[i64]) -> Vec<i64> {
    todo!()
}
