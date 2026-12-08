use std::time::Instant;

use q25_dedup::{baseline, dedup, measure};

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

fn main() {
    let n = 80_000usize;
    let seq = corpus(20261209, n, 10_000);

    let t0 = Instant::now();
    let want = baseline(&seq);
    let ms_base = t0.elapsed().as_secs_f64() * 1e3;

    let t0 = Instant::now();
    let (got, peak) = measure(|| dedup(&seq));
    let ms_new = t0.elapsed().as_secs_f64() * 1e3;

    let (_, base_peak) = measure(|| baseline(&seq));
    let same = got == want;
    println!(
        "dedup n={} unique={} out={} same={}",
        n,
        got.len(),
        want.len(),
        same
    );
    println!(
        "dedup ms_base={:.3} ms_new={:.3} speedup={:.2}x",
        ms_base,
        ms_new,
        ms_base / ms_new.max(1e-9)
    );
    println!(
        "dedup peak={} B base_peak={} B ratio={:.2} within60={}",
        peak,
        base_peak,
        peak as f64 / base_peak as f64,
        peak * 100 <= base_peak * 60
    );
}
