## V7 Studio | Iteration 26 | 15 December 2026

[Windows V6.5 baseline](test-runs/v7-baseline/samples.json) used the existing production main with temporary student data. Six seconds of idle sampling yielded 0.26% median and 1.80% p95 normalized process CPU and 408 MiB peak sampled RSS. Three seconds minimized yielded 0% median. An unrelated or unclassified GPU workload was visible in the global sample. Systemwide counters do not isolate this app.
