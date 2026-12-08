
import time
import tracemalloc

import cases
import core


def cap_of(max_mb):
    return 1024 + 16 * max_mb


def main():
    tracemalloc.start()
    for name in ("sz1", "sz3", "sz8", "sz32", "szmix", "ragged"):
        c = cases.mb_case(name)
        c["samples"].reset_pulls()
        before = tracemalloc.get_traced_memory()[0]
        tracemalloc.reset_peak()
        t0 = time.perf_counter()
        got = core.combine(c["samples"], c["groups"])
        dt = time.perf_counter() - t0
        cur, peak = tracemalloc.get_traced_memory()
        print("case=%-7s tokens=%4d max_mb=%2d  err=%.2e  pulls=%4d/%4d  "
              "peak=%5dB cap=%5dB  ms=%.3f"
              % (name, c["tokens"], c["max_mb"],
                 abs(got - c["truth"]) / abs(c["truth"]),
                 c["samples"].pulls, c["tokens"], peak - before,
                 cap_of(c["max_mb"]), dt * 1e3))
    tracemalloc.stop()


if __name__ == "__main__":
    main()
