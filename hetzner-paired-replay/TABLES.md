# Recorded full-block results

Times are milliseconds per block. CPU and wall columns show medians.
CPU changes are medians of per-pair differences and percentages. Negative means less CPU.
Each worker count excludes the participating caller. Each row has 623 inputs.

## AUTO, public wrapper before and after dispatch changes

| SHA | SHRINCS / Schnorr | Workers | Paths | Pairs | CPU old / new | CPU delta | CPU change | Wall old / new | Wall p95 old / new |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| SHA-NI | 623 / 0 | 4 | before to after | 24 | 65.456 / 38.880 | -26.0710 | -40.17% | 15.398 / 9.998 | 16.344 / 10.813 |
| SHA-NI | 623 / 0 | 8 | before to after | 24 | 65.916 / 39.459 | -26.5245 | -40.21% | 9.778 / 6.819 | 10.683 / 7.574 |
| SHA-NI | 312 / 311 | 4 | before to after | 24 | 45.773 / 32.740 | -13.1780 | -28.73% | 10.982 / 8.343 | 12.188 / 8.822 |
| SHA-NI | 312 / 311 | 8 | before to after | 24 | 46.752 / 33.462 | -13.2880 | -28.51% | 7.208 / 5.685 | 7.473 / 6.166 |
| SHA-NI | 62 / 561 | 4 | before to after | 24 | 29.883 / 27.324 | -2.4890 | -8.29% | 7.340 / 6.772 | 7.646 / 7.151 |
| SHA-NI | 62 / 561 | 8 | before to after | 24 | 30.849 / 27.965 | -2.7570 | -8.84% | 4.882 / 4.565 | 5.570 / 5.476 |
| SHA-NI | 0 / 623 | 4 | before to after | 24 | 26.056 / 25.823 | -0.0835 | -0.31% | 6.426 / 6.355 | 6.732 / 8.404 |
| SHA-NI | 0 / 623 | 8 | before to after | 24 | 26.591 / 26.374 | -0.1875 | -0.71% | 4.262 / 4.239 | 4.445 / 4.370 |
## MIX, separate comparisons on the same guest

| SHA | SHRINCS / Schnorr | Workers | Paths | Pairs | CPU old / new | CPU delta | CPU change | Wall old / new | Wall p95 old / new |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| SHA-NI | 62 / 561 | 4 | A to C | 120 | 30.049 / 27.384 | -2.7135 | -9.07% | 7.023 / 6.460 | 7.648 / 6.973 |
| SHA-NI | 62 / 561 | 4 | A to B | 120 | 30.049 / 27.247 | -2.8440 | -9.43% | 7.023 / 6.443 | 7.648 / 7.079 |
| SHA-NI | 62 / 561 | 4 | A to R | 120 | 30.049 / 29.953 | -0.0695 | -0.23% | 7.023 / 7.002 | 7.648 / 7.619 |
| SHA-NI | 62 / 561 | 8 | A to C | 120 | 30.154 / 27.570 | -2.5440 | -8.48% | 4.444 / 4.137 | 4.937 / 4.608 |
| SHA-NI | 62 / 561 | 8 | A to B | 120 | 30.154 / 27.477 | -2.6700 | -8.85% | 4.444 / 4.136 | 4.937 / 4.831 |
| SHA-NI | 62 / 561 | 8 | A to R | 120 | 30.154 / 30.172 | +0.0000 | 0.00% | 4.444 / 4.467 | 4.937 / 4.922 |
| SHA-NI | 0 / 623 | 4 | A to B | 30 | 25.790 / 25.689 | -0.1605 | -0.62% | 6.049 / 6.010 | 6.525 / 6.553 |
| SHA-NI | 0 / 623 | 8 | A to B | 30 | 26.174 / 26.029 | -0.1860 | -0.72% | 3.880 / 3.858 | 4.281 / 4.189 |

## Slowest four-worker AUTO all-Schnorr candidate sample

Group 22, equal2. Wall time 32.486 ms, caller CPU 6.767 ms. Estimated non-caller CPU changed by +27.208 ms against its paired baseline. This maximum is distinct from p95.
