# Comparison results

Quality is measured against the exact top-k. Spark rows are batch jobs that include reading the parquet file, and `spark_freqItems` returns no counts.

![quality](figures/quality.png)

![throughput](figures/throughput.png)

## Column `Opening` (N = 3,407,414, distinct = 2,806)

| Algorithm | Budget | Params | Precision@k | Recall@k | Rel. count err | Wall s | Items/s | Model size | tracemalloc peak |
|---|---|---|---|---|---|---|---|---|---|
| exact | - | - | 1.000 | 1.000 | 0.000 | 0.46 | 7,415,432 | 43.8 KiB | - |
| misra_gries | 64 B | {'k': 4} | 0.000 | 0.000 | 1.000 | 0.55 | 6,203,748 | 64 B | 6.3 KiB |
| misra_gries | 128 B | {'k': 8} | 0.000 | 0.000 | 1.000 | 0.57 | 5,981,918 | 128 B | 6.3 KiB |
| misra_gries | 256 B | {'k': 16} | 0.000 | 0.000 | 1.000 | 0.54 | 6,281,501 | 256 B | 6.6 KiB |
| misra_gries | 512 B | {'k': 32} | 0.300 | 0.300 | 1.000 | 0.55 | 6,182,336 | 512 B | 7.0 KiB |
| misra_gries | 1.0 KiB | {'k': 64} | 0.600 | 0.600 | 0.990 | 0.54 | 6,280,789 | 1.0 KiB | 9.8 KiB |
| misra_gries | 2.0 KiB | {'k': 128} | 1.000 | 1.000 | 0.594 | 0.57 | 5,999,718 | 2.0 KiB | 18.2 KiB |
| misra_gries | 4.0 KiB | {'k': 256} | 1.000 | 1.000 | 0.260 | 0.55 | 6,231,435 | 4.0 KiB | 32.0 KiB |
| misra_gries | 16.0 KiB | {'k': 1024} | 1.000 | 1.000 | 0.026 | 0.52 | 6,505,338 | 16.0 KiB | 121.6 KiB |
| misra_gries | 64.0 KiB | {'k': 4096} | 1.000 | 1.000 | 0.000 | 0.45 | 7,569,069 | 64.0 KiB | 180.7 KiB |
| space_saving | 64 B | {'k': 2} | 0.000 | 0.000 | 1.000 | 1.10 | 3,097,473 | 48 B | 3.1 KiB |
| space_saving | 128 B | {'k': 5} | 0.000 | 0.000 | 1.000 | 1.45 | 2,352,173 | 120 B | 6.0 KiB |
| space_saving | 256 B | {'k': 10} | 0.100 | 0.100 | 1.939 | 1.57 | 2,166,506 | 240 B | 9.3 KiB |
| space_saving | 512 B | {'k': 21} | 0.100 | 0.100 | 1.342 | 1.72 | 1,976,201 | 504 B | 14.0 KiB |
| space_saving | 1.0 KiB | {'k': 42} | 0.500 | 0.500 | 0.950 | 1.88 | 1,814,781 | 1008 B | 21.1 KiB |
| space_saving | 2.0 KiB | {'k': 85} | 0.800 | 0.800 | 0.201 | 2.24 | 1,521,270 | 2.0 KiB | 89.4 KiB |
| space_saving | 4.0 KiB | {'k': 170} | 1.000 | 1.000 | 0.000 | 2.23 | 1,529,717 | 4.0 KiB | 171.7 KiB |
| space_saving | 16.0 KiB | {'k': 682} | 1.000 | 1.000 | 0.000 | 1.44 | 2,366,692 | 16.0 KiB | 633.5 KiB |
| space_saving | 64.0 KiB | {'k': 2730} | 1.000 | 1.000 | 0.000 | 1.00 | 3,400,158 | 64.0 KiB | 2,385.5 KiB |
| count_sketch | 2.0 KiB | {'depth': 4, 'width': 28, 'candidates': 100} | 0.100 | 0.100 | 0.951 | 13.15 | 259,140 | 2.0 KiB | 99.8 KiB |
| count_sketch | 4.0 KiB | {'depth': 4, 'width': 156, 'candidates': 100} | 0.900 | 0.900 | 0.254 | 13.28 | 256,673 | 4.0 KiB | 115.7 KiB |
| count_sketch | 16.0 KiB | {'depth': 4, 'width': 924, 'candidates': 100} | 1.000 | 1.000 | 0.027 | 14.20 | 240,016 | 16.0 KiB | 218.1 KiB |
| count_sketch | 64.0 KiB | {'depth': 4, 'width': 3996, 'candidates': 100} | 1.000 | 1.000 | 0.015 | 14.09 | 241,845 | 64.0 KiB | 401.3 KiB |
| reservoir | 64 B | {'s': 8} | 0.125 | 0.100 | 1.751 | 0.83 | 4,107,444 | 64 B | 4.7 KiB |
| reservoir | 128 B | {'s': 16} | 0.100 | 0.100 | 1.276 | 0.82 | 4,138,089 | 128 B | 4.8 KiB |
| reservoir | 256 B | {'s': 32} | 0.000 | 0.000 | 1.000 | 0.81 | 4,207,988 | 256 B | 4.9 KiB |
| reservoir | 512 B | {'s': 64} | 0.100 | 0.100 | 1.009 | 0.84 | 4,040,910 | 512 B | 5.1 KiB |
| reservoir | 1.0 KiB | {'s': 128} | 0.300 | 0.300 | 1.077 | 0.81 | 4,210,022 | 1.0 KiB | 5.6 KiB |
| reservoir | 2.0 KiB | {'s': 256} | 0.500 | 0.500 | 0.900 | 0.85 | 4,023,430 | 2.0 KiB | 6.7 KiB |
| reservoir | 4.0 KiB | {'s': 512} | 0.600 | 0.600 | 0.540 | 0.84 | 4,036,968 | 4.0 KiB | 8.6 KiB |
| reservoir | 16.0 KiB | {'s': 2048} | 0.900 | 0.900 | 0.220 | 0.83 | 4,086,847 | 16.0 KiB | 22.3 KiB |
| reservoir | 64.0 KiB | {'s': 8192} | 0.900 | 0.900 | 0.180 | 0.83 | 4,126,795 | 64.0 KiB | 70.1 KiB |
| ds_frequent | 128 B | {'lg_max_k': 3} | 0.000 | 0.000 | 1.000 | 0.73 | 4,651,758 | 128 B | 1.6 KiB |
| ds_frequent | 256 B | {'lg_max_k': 4} | 0.100 | 0.100 | 1.676 | 0.73 | 4,637,324 | 256 B | 1.6 KiB |
| ds_frequent | 512 B | {'lg_max_k': 5} | 0.100 | 0.100 | 1.256 | 0.74 | 4,617,183 | 512 B | 1.6 KiB |
| ds_frequent | 1.0 KiB | {'lg_max_k': 6} | 0.400 | 0.400 | 0.859 | 0.75 | 4,515,464 | 1.0 KiB | 1.6 KiB |
| ds_frequent | 2.0 KiB | {'lg_max_k': 7} | 0.900 | 0.900 | 0.103 | 0.75 | 4,547,950 | 2.0 KiB | 1.5 KiB |
| ds_frequent | 4.0 KiB | {'lg_max_k': 8} | 1.000 | 1.000 | 0.000 | 0.70 | 4,873,583 | 4.0 KiB | 1.5 KiB |
| ds_frequent | 16.0 KiB | {'lg_max_k': 10} | 1.000 | 1.000 | 0.000 | 0.63 | 5,383,442 | 16.0 KiB | 1.5 KiB |
| ds_frequent | 64.0 KiB | {'lg_max_k': 12} | 1.000 | 1.000 | 0.000 | 0.55 | 6,159,569 | 64.0 KiB | 1.5 KiB |
| ds_count_min | 2.0 KiB | {'depth': 4, 'width': 14, 'candidates': 100} | 0.100 | 0.100 | 1.364 | 5.28 | 644,768 | 2.0 KiB | 94.6 KiB |
| ds_count_min | 4.0 KiB | {'depth': 4, 'width': 78, 'candidates': 100} | 0.800 | 0.800 | 0.770 | 4.78 | 712,385 | 4.0 KiB | 93.5 KiB |
| ds_count_min | 16.0 KiB | {'depth': 4, 'width': 462, 'candidates': 100} | 1.000 | 1.000 | 0.036 | 4.92 | 693,115 | 16.0 KiB | 92.5 KiB |
| ds_count_min | 64.0 KiB | {'depth': 4, 'width': 1998, 'candidates': 100} | 1.000 | 1.000 | 0.000 | 4.93 | 691,715 | 64.0 KiB | 89.2 KiB |
| spark_freqItems | 64 B | {'candidates_returned': 4} | 0.000 | 0.000 | - | 0.32 | 10,703,143 | - | - |
| spark_cms_rerank | 64 B | {'candidates_reranked': 4} | 0.000 | 0.000 | 1.000 | 0.35 | 9,658,063 | - | - |
| spark_freqItems | 128 B | {'candidates_returned': 4} | 0.000 | 0.000 | - | 0.24 | 14,107,903 | - | - |
| spark_cms_rerank | 128 B | {'candidates_reranked': 4} | 0.000 | 0.000 | 1.000 | 0.22 | 15,560,076 | - | - |
| spark_freqItems | 256 B | {'candidates_returned': 2} | 0.000 | 0.100 | - | 0.22 | 15,832,516 | - | - |
| spark_cms_rerank | 256 B | {'candidates_reranked': 2} | 0.500 | 0.100 | 1.229 | 0.24 | 14,169,715 | - | - |
| spark_freqItems | 512 B | {'candidates_returned': 29} | 0.207 | 0.400 | - | 0.21 | 16,091,250 | - | - |
| spark_cms_rerank | 512 B | {'candidates_reranked': 29} | 0.200 | 0.200 | 1.137 | 0.22 | 15,804,603 | - | - |
| spark_freqItems | 1.0 KiB | {'candidates_returned': 58} | 0.431 | 1.000 | - | 0.22 | 15,550,100 | - | - |
| spark_cms_rerank | 1.0 KiB | {'candidates_reranked': 58} | 0.800 | 0.800 | 0.743 | 0.19 | 17,735,411 | - | - |
| spark_freqItems | 2.0 KiB | {'candidates_returned': 70} | 0.600 | 1.000 | - | 0.24 | 14,083,197 | - | - |
| spark_cms_rerank | 2.0 KiB | {'candidates_reranked': 70} | 0.900 | 0.900 | 0.317 | 0.18 | 18,655,357 | - | - |
| spark_freqItems | 4.0 KiB | {'candidates_returned': 155} | 0.774 | 1.000 | - | 0.22 | 15,409,733 | - | - |
| spark_cms_rerank | 4.0 KiB | {'candidates_reranked': 155} | 0.900 | 0.900 | 0.116 | 0.18 | 18,947,941 | - | - |
| spark_freqItems | 16.0 KiB | {'candidates_returned': 880} | 0.906 | 1.000 | - | 0.24 | 14,027,042 | - | - |
| spark_cms_rerank | 16.0 KiB | {'candidates_reranked': 880} | 1.000 | 1.000 | 0.009 | 0.23 | 14,868,396 | - | - |
| spark_freqItems | 64.0 KiB | {'candidates_returned': 2806} | 1.000 | 1.000 | - | 0.22 | 15,294,499 | - | - |
| spark_cms_rerank | 64.0 KiB | {'candidates_reranked': 2806} | 1.000 | 1.000 | 0.000 | 0.34 | 10,019,127 | - | - |

### Recall@k by budget

| Algorithm | 64 B | 128 B | 256 B | 512 B | 1.0 KiB | 2.0 KiB | 4.0 KiB | 16.0 KiB | 64.0 KiB |
|---|---|---|---|---|---|---|---|---|---|
| misra_gries | 0.000 | 0.000 | 0.000 | 0.300 | 0.600 | 1.000 | 1.000 | 1.000 | 1.000 |
| space_saving | 0.000 | 0.000 | 0.100 | 0.100 | 0.500 | 0.800 | 1.000 | 1.000 | 1.000 |
| count_sketch | - | - | - | - | - | 0.100 | 0.900 | 1.000 | 1.000 |
| reservoir | 0.100 | 0.100 | 0.000 | 0.100 | 0.300 | 0.500 | 0.600 | 0.900 | 0.900 |
| ds_frequent | - | 0.000 | 0.100 | 0.100 | 0.400 | 0.900 | 1.000 | 1.000 | 1.000 |
| ds_count_min | - | - | - | - | - | 0.100 | 0.800 | 1.000 | 1.000 |
| spark_freqItems | 0.000 | 0.000 | 0.100 | 0.400 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| spark_cms_rerank | 0.000 | 0.000 | 0.100 | 0.200 | 0.800 | 0.900 | 0.900 | 1.000 | 1.000 |

### Relative count error by budget

| Algorithm | 64 B | 128 B | 256 B | 512 B | 1.0 KiB | 2.0 KiB | 4.0 KiB | 16.0 KiB | 64.0 KiB |
|---|---|---|---|---|---|---|---|---|---|
| misra_gries | 1.000 | 1.000 | 1.000 | 1.000 | 0.990 | 0.594 | 0.260 | 0.026 | 0.000 |
| space_saving | 1.000 | 1.000 | 1.939 | 1.342 | 0.950 | 0.201 | 0.000 | 0.000 | 0.000 |
| count_sketch | - | - | - | - | - | 0.951 | 0.254 | 0.027 | 0.015 |
| reservoir | 1.751 | 1.276 | 1.000 | 1.009 | 1.077 | 0.900 | 0.540 | 0.220 | 0.180 |
| ds_frequent | - | 1.000 | 1.676 | 1.256 | 0.859 | 0.103 | 0.000 | 0.000 | 0.000 |
| ds_count_min | - | - | - | - | - | 1.364 | 0.770 | 0.036 | 0.000 |
| spark_freqItems | - | - | - | - | - | - | - | - | - |
| spark_cms_rerank | 1.000 | 1.000 | 1.229 | 1.137 | 0.743 | 0.317 | 0.116 | 0.009 | 0.000 |

### Throughput (items/s) by budget

| Algorithm | 64 B | 128 B | 256 B | 512 B | 1.0 KiB | 2.0 KiB | 4.0 KiB | 16.0 KiB | 64.0 KiB |
|---|---|---|---|---|---|---|---|---|---|
| misra_gries | 6,203,748 | 5,981,918 | 6,281,501 | 6,182,336 | 6,280,789 | 5,999,718 | 6,231,435 | 6,505,338 | 7,569,069 |
| space_saving | 3,097,473 | 2,352,173 | 2,166,506 | 1,976,201 | 1,814,781 | 1,521,270 | 1,529,717 | 2,366,692 | 3,400,158 |
| count_sketch | - | - | - | - | - | 259,140 | 256,673 | 240,016 | 241,845 |
| reservoir | 4,107,444 | 4,138,089 | 4,207,988 | 4,040,910 | 4,210,022 | 4,023,430 | 4,036,968 | 4,086,847 | 4,126,795 |
| ds_frequent | - | 4,651,758 | 4,637,324 | 4,617,183 | 4,515,464 | 4,547,950 | 4,873,583 | 5,383,442 | 6,159,569 |
| ds_count_min | - | - | - | - | - | 644,768 | 712,385 | 693,115 | 691,715 |
| spark_freqItems | 10,703,143 | 14,107,903 | 15,832,516 | 16,091,250 | 15,550,100 | 14,083,197 | 15,409,733 | 14,027,042 | 15,294,499 |
| spark_cms_rerank | 9,658,063 | 15,560,076 | 14,169,715 | 15,804,603 | 17,735,411 | 18,655,357 | 18,947,941 | 14,868,396 | 10,019,127 |

