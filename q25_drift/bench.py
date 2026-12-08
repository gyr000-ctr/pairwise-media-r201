
import time

import cases
import core


def main():
    for name in ("short", "long", "big"):
        c = cases.drift_case(name)
        core.reset_stats()
        t0 = time.perf_counter()
        mean, var = core.summary(iter(c["values"]))
        dt = time.perf_counter() - t0
        st = core.stats()
        print("case=%-6s n=%5d  mean_err=%.2e  var_err=%.2e  passes=%d  peak=%d  ms=%.3f"
              % (name, c["count"],
                 abs(mean - c["mean"]) / abs(c["mean"]),
                 abs(var - c["var"]) / abs(c["var"]),
                 st["passes"], st["peak"], dt * 1e3))


if __name__ == "__main__":
    main()
