use std::collections::HashSet;
use std::time::Instant;

use q25_dedup::{baseline, dedup, measure};

/// 按种子造高重复率序列：取值来自 pool 个池子，重复率随 n 增大而升高。
fn corpus(seed: u64, n: usize, pool: i64) -> Vec<i64> {
    let mut s = seed | 1;
    let mut out = Vec::with_capacity(n);
    for _ in 0..n {
        s = s
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        let r = (s >> 33) as i64;
        out.push(r.rem_euclid(pool) - pool / 2);
    }
    out
}

#[test]
fn small_literal_cases() {
    assert_eq!(dedup(&[3, 1, 3, 2, 1, 2]), vec![3, 1, 2]);
    assert!(dedup(&[]).is_empty());
    assert_eq!(dedup(&[7]), vec![7]);
    assert_eq!(dedup(&[-1, -1, 2, -1, 2]), vec![-1, 2]);
    assert_eq!(dedup(&[i64::MIN, i64::MAX, i64::MIN]), vec![i64::MIN, i64::MAX]);
}

#[test]
fn matches_current_implementation() {
    let seq = corpus(7, 8_000, 500);
    assert_eq!(dedup(&seq), baseline(&seq));
}

#[test]
fn no_duplicates_and_first_occurrence_order() {
    let seq = corpus(11, 8_000, 500);
    let got = dedup(&seq);
    let distinct: HashSet<i64> = seq.iter().copied().collect();
    assert_eq!(got.len(), distinct.len(), "结果条数应等于不同值的个数");
    assert_eq!(got.iter().collect::<HashSet<_>>().len(), got.len(), "结果里仍有重复值");
    // 结果必须是输入的一个保序子序列：每个值在结果里的位置对得上它第一次出现的位置
    let mut pos = 0usize;
    for &x in &got {
        while pos < seq.len() && seq[pos] != x {
            pos += 1;
        }
        assert!(pos < seq.len(), "结果里出现了输入中没有的值，或顺序被改变");
        pos += 1;
    }
}

#[test]
fn beats_baseline_by_8x() {
    let seq = corpus(3, 80_000, 10_000);
    let mut base = f64::INFINITY;
    for _ in 0..2 {
        let t = Instant::now();
        let out = baseline(&seq);
        std::hint::black_box(&out);
        base = base.min(t.elapsed().as_secs_f64());
    }
    let mut new = f64::INFINITY;
    for _ in 0..3 {
        let t = Instant::now();
        let out = dedup(&seq);
        std::hint::black_box(&out);
        new = new.min(t.elapsed().as_secs_f64());
    }
    assert!(
        base / new >= 8.0,
        "加速比 {:.2}x 未到 8x（基准 {:.3} ms，当前 {:.3} ms）",
        base / new,
        base * 1e3,
        new * 1e3
    );
}

#[test]
fn peak_memory_within_60_percent_of_baseline() {
    let seq = corpus(5, 80_000, 10_000);
    let (_, base_peak) = measure(|| baseline(&seq));
    let (got, peak) = measure(|| dedup(&seq));
    assert!(
        peak * 100 <= base_peak * 60,
        "峰值内存 {} B，基准 {} B，超过基准的 60%",
        peak,
        base_peak
    );
    assert!(!got.is_empty());
}
