
import time

import cases
import core


def main():
    for name in ("flat", "ragged", "skew"):
        c = cases.mb_case(name)
        core.reset_stats()
        t0 = time.perf_counter()
        got = core.combine(c["samples"], c["groups"])
        dt = time.perf_counter() - t0
        st = core.stats()
        err = abs(got - c["truth"]) / abs(c["truth"])
        print("case=%-7s tokens=%4d groups=%d  err=%.2e  extra=%d  ms=%.3f"
              % (name, c["tokens"], len(c["groups"]), err, st["extra"], dt * 1e3))


if __name__ == "__main__":
    main()
