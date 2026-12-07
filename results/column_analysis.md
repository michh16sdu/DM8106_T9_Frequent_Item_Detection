# Column skew analysis (N = 3,407,414 games)

Top-10 share = fraction of all items that belong to the 10 most frequent values. s = fitted Zipf exponent (slope of log-frequency vs log-rank over the first 1000 ranks, R² of the fit shown). Normalised entropy 1.0 means perfectly uniform.

| Column | Distinct | Top-1 share | Top-k share | Zipf s | R² | Norm. entropy |
|---|---|---|---|---|---|---|
| Result | 4 | 0.489 | 1.000 | nan | nan | 0.64 |
| Termination | 5 | 0.675 | 1.000 | 7.26 | 0.88 | 0.40 |
| WhiteTitle | 13 | 0.938 | 0.999 | 3.25 | 0.90 | 0.13 |
| TimeControl | 323 | 0.342 | 0.970 | 2.79 | 0.98 | 0.31 |
| UTCDate | 12 | 0.094 | 0.846 | 0.06 | 0.69 | 1.00 |
| Event | 8,463 | 0.433 | 0.839 | 0.76 | 0.92 | 0.28 |
| WhiteRatingDiff | 473 | 0.152 | 0.831 | 2.90 | 0.98 | 0.44 |
| ECO | 495 | 0.059 | 0.311 | 1.75 | 0.78 | 0.79 |
| Opening | 2,806 | 0.016 | 0.129 | 1.00 | 0.95 | 0.81 |
| WhiteElo | 1,144 | 0.004 | 0.036 | 1.87 | 0.62 | 0.88 |
| BlackElo | 1,140 | 0.004 | 0.036 | 1.87 | 0.62 | 0.88 |
| White | 91,645 | 0.000 | 0.003 | 0.26 | 0.98 | 0.93 |
| Player (White+Black) | 97,238 | 0.000 | 0.003 | 0.26 | 0.98 | 0.93 |
| Black | 91,781 | 0.000 | 0.003 | 0.26 | 0.98 | 0.93 |
| UTCTime | 86,400 | 0.000 | 0.001 | 0.17 | 0.94 | 0.99 |
