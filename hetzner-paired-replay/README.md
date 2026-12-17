# Paired full-block replay on a second x86-64 guest

These are the recorded SHA-NI measurements behind the parallel verifier comparison. The timings came from a Hetzner guest reporting AMD EPYC Milan. The blocks were synthetic regtest blocks. The guest was distinct from the first benchmark environment. Exclusive use of physical cores was unverified.

From the repository root run the following with Python 3.10 or newer.

```sh
python3 hetzner-paired-replay/replay.py
```

This regenerates [the tables](TABLES.md) from the two CSVs offline. The script uses the Python standard library. It does no fresh timing or block validation. The serial experiment at the repository root is separate.

## What changed

**AUTO** compares the previous and changed automatic verifier through the public wrapper. Both builds use the experimental WOTS lanes implementation. The change affects stateless dispatch. With four and eight script workers, respectively, median paired process CPU fell by 40.17% and 40.21% for 623 SHRINCS spends, 28.73% and 28.51% for 312 SHRINCS plus 311 Schnorr, and 8.29% and 8.84% for 62 SHRINCS plus 561 Schnorr. Each comparison has 24 pairs. The caller participates in addition to the workers.

**All-Schnorr control.** Four-worker AUTO p95 rose from 6.732 to 8.404 ms while median wall time went from 6.426 to 6.355 ms. At eight workers p95 went from 4.445 to 4.370 ms. There were zero SHRINCS calls. With 24 pairs, p95 is the second-slowest observation. A later shared-host check also saw large tail differences between identical builds. It did not resolve the cause. Those later samples are outside this extract.

**MIX** used another driver and ordering on the same guest. Both libraries were resident. A used the original library with automatic selection via the extended API. C changed SHRINCS dispatch while keeping Schnorr fixed. B used the changed library for both. R ran A under another label. On 62/561 blocks, 120 matched groups per worker count gave 9.07% and 8.48% less paired CPU for A to C. A to B gave 9.43% and 8.85%. Unchanged A to R gave −0.23% and approximately zero. Separate all-Schnorr A to B groups had 30 pairs per worker count. Comparisons share observations. Do not add reductions across routes or experiments.

## Reading the samples

- The clock covers the research fork's ProcessNewBlock call after 200 history blocks. Each observation used a fresh process. Fixture preparation, direct warm-up and post-validation checks were outside the clock. No network propagation or production node performance is measured.
- fixtures.csv maps 12 targets to header hash, serialized block SHA-256, mix and weight in weight units. Each mix used three signed targets. Each block had 623 one-input, two-output payments plus coinbase. Weight varies by mix. SHRINCS inputs use stateless signatures.
- samples.csv contains phase, backend, worker count, fixture, matched group, position, route and times. Match within phase, backend, workers, mix and group on identical fixtures. Position gaps reflect omitted routes. No slow sample was filtered.
- CPU in microseconds is aggregate user plus system time. Divide by 1,000 for milliseconds. Wall, process-clock and caller-clock values are nanoseconds. Divide by 1,000,000 for milliseconds. Subtracting caller from process clock estimates aggregate non-caller CPU. The clocks cannot attribute queue delays or identify a cause for the slowest sample.
- CPU delta is the median within-pair difference. CPU percentage is the median of 100 × (new − old) / old. Neither need equal the change calculated from the displayed medians. Wall p95 uses rank ceil(0.95 × n) separately per route.
- Repeated fixtures and shared groups limit independence. Treat results as descriptive. See [build and data provenance](PROVENANCE.md) for exact pins and scope.
