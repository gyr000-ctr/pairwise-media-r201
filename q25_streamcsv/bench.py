
import time

import cases
import core


def main():
    for name in ("small", "quoted", "wide"):
        c = cases.csv_case(name)
        core.reset_stats()
        t0 = time.perf_counter()
        rows = core.feed([c["data"]])
        dt = time.perf_counter() - t0
        st = core.stats()
        print("case=%-7s bytes=%6d rows=%4d  per_byte=%.2f  peak=%d/%d  ms=%.3f"
              % (name, len(c["data"]), len(rows),
                 st["scanned"] / float(max(1, st["bytes"])),
                 st["peak"], c["longest"], dt * 1e3))
        t0 = time.perf_counter()
        core.feed(c["chunks"]["mixed"])
        print("           split_chunks=%4d  ms=%.3f"
              % (len(c["chunks"]["mixed"]), (time.perf_counter() - t0) * 1e3))


if __name__ == "__main__":
    main()
