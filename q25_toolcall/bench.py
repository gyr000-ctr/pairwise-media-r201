
import time

import cases
import core


def main():
    for name in ("mixed", "burst", "tiny"):
        c = cases.tool_case(name)
        core.reset_stats()
        t0 = time.perf_counter()
        got = core.scan([c["data"]])
        dt = time.perf_counter() - t0
        st = core.stats()
        chunks = c["chunks"]["mixed"]
        core.reset_stats()
        t0 = time.perf_counter()
        core.scan(chunks)
        dt2 = time.perf_counter() - t0
        st2 = core.stats()
        print("case=%-6s bytes=%5d objs=%d  rescan/chunk=%.1f  peak=%d/%d  ms=%.3f  split_ms=%.3f"
              % (name, len(c["data"]), len(got),
                 st2["rescan"] / float(max(1, len(chunks))),
                 st["peak"], c["longest"], dt * 1e3, dt2 * 1e3))


if __name__ == "__main__":
    main()
