# Rey v0.4.0 final single-core tables

## fib-recursive

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| C++ / G++ | 0.0157258 s | 2,096 KiB | 29,280 B | 0.351032 s |
| C / GCC | 0.0160604 s | 2,096 KiB | 29,200 B | 0.265408 s |
| C / Clang | 0.0222407 s | 2,092 KiB | 25,320 B | 0.171137 s |
| C++ / Clang++ | 0.0222954 s | 3,912 KiB | 25,416 B | 0.276887 s |
| Rust / rustc | 0.0237831 s | 2,176 KiB | 4,543,664 B | 0.461835 s |
| Zig | 0.024228 s | 2,104 KiB | 3,745,920 B | 10.6516 s |
| Go | 0.0403266 s | 1,868 KiB | 2,430,274 B | 0.0375189 s |
| Rey v0.4 | 0.0893183 s | 668 KiB | 747,453 B | 60.4643 s |
| Node | 0.364531 s | 53,100 KiB | — | — |
| Python | 0.756353 s | 12,004 KiB | — | — |

## n-body

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| C / Clang | 0.00188874 s | 2,092 KiB | 25,320 B | 0.170157 s |
| C++ / G++ | 0.00190498 s | 2,096 KiB | 29,280 B | 0.343345 s |
| Rust / rustc | 0.00195689 s | 2,176 KiB | 4,543,664 B | 0.457417 s |
| Zig | 0.00197773 s | 2,116 KiB | 3,745,920 B | 10.8086 s |
| Go | 0.00202105 s | 1,836 KiB | 2,430,274 B | 0.115999 s |
| C / GCC | 0.002113 s | 2,096 KiB | 29,200 B | 0.262995 s |
| C++ / Clang++ | 0.00247979 s | 3,880 KiB | 25,416 B | 0.268643 s |
| Rey v0.4 | 0.0210249 s | 944 KiB | 1,094,941 B | 63.1975 s |
| Python | 0.0217148 s | 12,036 KiB | — | — |
| Node | 0.0284469 s | 53,016 KiB | — | — |

## spectral-norm

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| C / Clang | 0.00188268 s | 2,092 KiB | 25,320 B | 0.169638 s |
| C++ / G++ | 0.00192267 s | 2,096 KiB | 29,280 B | 0.343283 s |
| C / GCC | 0.00193908 s | 2,096 KiB | 29,200 B | 0.263988 s |
| Zig | 0.00196525 s | 2,164 KiB | 3,745,920 B | 10.7926 s |
| Rust / rustc | 0.00199154 s | 2,256 KiB | 4,543,664 B | 0.459504 s |
| Go | 0.00212908 s | 1,868 KiB | 2,430,274 B | 0.116176 s |
| C++ / Clang++ | 0.00237925 s | 3,912 KiB | 25,416 B | 0.270376 s |
| Node | 0.0301894 s | 52,964 KiB | — | — |
| Python | 0.0401885 s | 12,176 KiB | — | — |
| Rey v0.4 | 0.0480611 s | 940 KiB | 1,091,134 B | 62.833 s |

## mandelbrot

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| C++ / G++ | 0.00498679 s | 2,096 KiB | 29,280 B | 0.343048 s |
| C / Clang | 0.00504675 s | 2,092 KiB | 25,320 B | 0.169107 s |
| Rust / rustc | 0.00506186 s | 2,176 KiB | 4,543,664 B | 0.457083 s |
| Zig | 0.00506459 s | 2,164 KiB | 3,745,920 B | 10.6869 s |
| C / GCC | 0.00508045 s | 2,096 KiB | 29,200 B | 0.261322 s |
| Go | 0.00529265 s | 1,868 KiB | 2,430,274 B | 0.039655 s |
| C++ / Clang++ | 0.00564906 s | 3,920 KiB | 25,416 B | 0.269218 s |
| Rey v0.4 | 0.0267912 s | 672 KiB | 752,193 B | 60.4964 s |
| Node | 0.0299711 s | 52,076 KiB | — | — |
| Python | 0.105045 s | 12,052 KiB | — | — |

## binary-trees

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Python | 0.0239407 s | 13,076 KiB | — | — |
| C++ / G++ | 0.0387664 s | 2,584 KiB | 29,280 B | 0.34681 s |
| C / GCC | 0.0390443 s | 2,608 KiB | 29,200 B | 0.263226 s |
| C / Clang | 0.0495829 s | 2,604 KiB | 25,320 B | 0.169624 s |
| C++ / Clang++ | 0.0499095 s | 4,400 KiB | 25,416 B | 0.272456 s |
| Zig | 0.0532959 s | 2,676 KiB | 3,745,920 B | 10.7697 s |
| Rust / rustc | 0.0571495 s | 2,636 KiB | 4,543,664 B | 0.460642 s |
| Go | 0.0830677 s | 7,336 KiB | 2,430,274 B | 0.126065 s |
| Node | 0.097211 s | 67,452 KiB | — | — |
| Rey v0.4 | 22.9078 s | 359,560 KiB | 1,055,362 B | 62.4077 s |

## fannkuch-redux

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Zig | 0.00358846 s | 2,164 KiB | 3,745,920 B | 10.6194 s |
| Rust / rustc | 0.00368035 s | 2,160 KiB | 4,543,664 B | 0.454868 s |
| C / Clang | 0.0037185 s | 2,092 KiB | 25,320 B | 0.168229 s |
| C / GCC | 0.00398123 s | 2,096 KiB | 29,200 B | 0.261668 s |
| C++ / G++ | 0.00400837 s | 2,096 KiB | 29,280 B | 0.341898 s |
| Go | 0.00405114 s | 1,836 KiB | 2,430,274 B | 0.12244 s |
| C++ / Clang++ | 0.00418999 s | 3,908 KiB | 25,416 B | 0.267067 s |
| Node | 0.0316527 s | 52,480 KiB | — | — |
| Python | 0.0802859 s | 12,004 KiB | — | — |
| Rey v0.4 | 0.708613 s | 944 KiB | 1,095,306 B | 62.86 s |

## fasta

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Zig | 0.00251781 s | 2,164 KiB | 3,745,920 B | 10.6208 s |
| C / Clang | 0.00251989 s | 2,092 KiB | 25,320 B | 0.168928 s |
| Rust / rustc | 0.00253088 s | 2,176 KiB | 4,543,664 B | 0.459484 s |
| Go | 0.00278944 s | 1,868 KiB | 2,430,274 B | 0.117237 s |
| C++ / Clang++ | 0.00302401 s | 3,916 KiB | 25,416 B | 0.268663 s |
| C++ / G++ | 0.00309013 s | 2,096 KiB | 29,280 B | 0.342646 s |
| C / GCC | 0.00311998 s | 2,096 KiB | 29,200 B | 0.263037 s |
| Node | 0.0354039 s | 53,124 KiB | — | — |
| Rey v0.4 | 0.0470562 s | 956 KiB | 1,042,801 B | 63.1531 s |
| Python | 0.0525792 s | 12,036 KiB | — | — |

## k-nucleotide

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| C++ / G++ | 0.00276703 s | 2,224 KiB | 29,280 B | 0.341913 s |
| C / Clang | 0.00284163 s | 2,220 KiB | 25,320 B | 0.169093 s |
| C / GCC | 0.00290397 s | 2,224 KiB | 29,200 B | 0.262775 s |
| Zig | 0.00306422 s | 2,292 KiB | 3,745,920 B | 10.7318 s |
| C++ / Clang++ | 0.00314888 s | 3,920 KiB | 25,416 B | 0.268879 s |
| Rust / rustc | 0.00369241 s | 2,264 KiB | 4,543,664 B | 0.456785 s |
| Go | 0.00694535 s | 1,964 KiB | 2,430,274 B | 0.116603 s |
| Node | 0.033777 s | 52,516 KiB | — | — |
| Python | 0.0575299 s | 12,180 KiB | — | — |
| Rey v0.4 | 0.0907227 s | 932 KiB | 1,085,158 B | 62.5615 s |

## float-matmul

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| C / Clang | 0.00208491 s | 2,220 KiB | 25,320 B | 0.167547 s |
| C++ / G++ | 0.00226409 s | 2,200 KiB | 29,280 B | 0.340924 s |
| C / GCC | 0.00233966 s | 2,224 KiB | 29,200 B | 0.261699 s |
| Zig | 0.00234343 s | 2,292 KiB | 3,745,920 B | 10.7416 s |
| Rust / rustc | 0.00254416 s | 2,416 KiB | 4,543,664 B | 0.455012 s |
| C++ / Clang++ | 0.00275823 s | 4,048 KiB | 25,416 B | 0.267261 s |
| Go | 0.0027718 s | 1,996 KiB | 2,430,274 B | 0.127891 s |
| Node | 0.0278392 s | 52,420 KiB | — | — |
| Python | 0.044579 s | 12,820 KiB | — | — |
| Rey v0.4 | 0.394252 s | 1,452 KiB | 1,089,827 B | 62.7859 s |

## sieve

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Rust / rustc | 0.0061293 s | 4,032 KiB | 4,543,664 B | 0.454949 s |
| Zig | 0.00660706 s | 3,812 KiB | 3,745,920 B | 10.6307 s |
| C / Clang | 0.00666418 s | 3,660 KiB | 25,320 B | 0.168137 s |
| C++ / Clang++ | 0.00697851 s | 5,128 KiB | 25,416 B | 0.267057 s |
| C / GCC | 0.00766194 s | 3,612 KiB | 29,200 B | 0.262347 s |
| C++ / G++ | 0.00774206 s | 3,616 KiB | 29,280 B | 0.340683 s |
| Go | 0.00792116 s | 3,756 KiB | 2,430,274 B | 0.115879 s |
| Node | 0.0425191 s | 55,180 KiB | — | — |
| Python | 0.0723664 s | 15,844 KiB | — | — |
| Rey v0.4 | 2.03251 s | 33,848 KiB | 1,103,219 B | 63.3035 s |

## quicksort-10m

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Rust / rustc | 0.206665 s | 41,152 KiB | 4,543,608 B | 0.454281 s |
| Zig | 0.843084 s | 40,692 KiB | 3,747,968 B | 10.7535 s |
| C++ / Clang++ | 1.41433 s | 81,296 KiB | 25,416 B | 0.269012 s |
| C / Clang | 1.41464 s | 79,820 KiB | 25,320 B | 0.169711 s |
| C / GCC | 1.44955 s | 79,776 KiB | 29,200 B | 0.261396 s |
| C++ / G++ | 1.451 s | 79,776 KiB | 29,280 B | 0.338682 s |
| Go | 1.59326 s | 41,164 KiB | 2,430,274 B | 0.115731 s |
| Node | 2.49767 s | 245,764 KiB | — | — |
| Python | 18.733 s | 403,968 KiB | — | — |
| Rey v0.4 | 144.074 s | 263,172 KiB | 1,115,795 B | 63.6821 s |

## mergesort-10m

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Zig | 0.679004 s | 79,860 KiB | 3,745,920 B | 10.7433 s |
| C++ / Clang++ | 0.709581 s | 81,288 KiB | 25,416 B | 0.270698 s |
| C / Clang | 0.710657 s | 79,776 KiB | 25,320 B | 0.170586 s |
| C++ / G++ | 1.03678 s | 79,768 KiB | 29,280 B | 0.34242 s |
| C / GCC | 1.0385 s | 79,764 KiB | 29,200 B | 0.263461 s |
| Rust / rustc | 1.06688 s | 80,192 KiB | 4,543,664 B | 0.461606 s |
| Go | 1.10024 s | 80,460 KiB | 2,430,274 B | 0.119746 s |
| Node | 2.22479 s | 131,520 KiB | — | — |
| Python | 29.0199 s | 482,052 KiB | — | — |
| Rey v0.4 | 219.27 s | 525,316 KiB | 1,115,140 B | 63.6157 s |

## string-building

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| C / Clang | 0.00287632 s | 2,196 KiB | 25,320 B | 0.168639 s |
| Zig | 0.00296966 s | 2,212 KiB | 3,745,920 B | 10.6777 s |
| Rust / rustc | 0.00308082 s | 2,448 KiB | 4,543,664 B | 0.455872 s |
| C++ / Clang++ | 0.00311174 s | 4,036 KiB | 25,416 B | 0.268733 s |
| C++ / G++ | 0.00322079 s | 2,200 KiB | 29,280 B | 0.343261 s |
| Go | 0.00330976 s | 2,380 KiB | 2,430,274 B | 0.117182 s |
| C / GCC | 0.00337761 s | 2,200 KiB | 29,200 B | 0.262487 s |
| Node | 0.0768034 s | 84,892 KiB | — | — |
| Python | 0.0840741 s | 17,024 KiB | — | — |
| Rey v0.4 | 0.486661 s | 9,272 KiB | 1,102,092 B | 63.2461 s |

## json-ish-parse

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Zig | 0.0022737 s | 2,164 KiB | 3,747,968 B | 10.6846 s |
| Rust / rustc | 0.0034439 s | 2,164 KiB | 4,543,608 B | 0.458713 s |
| C++ / G++ | 0.00390224 s | 2,156 KiB | 29,280 B | 0.340722 s |
| C / GCC | 0.00393775 s | 2,156 KiB | 29,200 B | 0.261759 s |
| C / Clang | 0.00396103 s | 2,152 KiB | 25,320 B | 0.168626 s |
| C++ / Clang++ | 0.00449755 s | 3,920 KiB | 25,416 B | 0.269032 s |
| Node | 0.0483725 s | 52,972 KiB | — | — |
| Go | 0.0867664 s | 6,604 KiB | 2,430,274 B | 0.115396 s |
| Python | 0.141697 s | 12,184 KiB | — | — |
| Rey v0.4 | 2.58345 s | 700 KiB | 780,514 B | 61.5324 s |

## compile-time-throughput

| Lang | Run median | Peak RAM | Binary size | Compile time |
|---|---:|---:|---:|---:|
| Rey v0.4 compiler | 43.8753 s | 1,504,572 KiB | 450,409 B | 43.8753 s |
| C / Clang (unsupported) | unsupported | unsupported | unsupported | unsupported |
| C / GCC (unsupported) | unsupported | unsupported | unsupported | unsupported |
| C++ / Clang++ (unsupported) | unsupported | unsupported | unsupported | unsupported |
| C++ / G++ (unsupported) | unsupported | unsupported | unsupported | unsupported |
| Go (unsupported) | unsupported | unsupported | unsupported | unsupported |
| Node (unsupported) | unsupported | unsupported | unsupported | unsupported |
| Python (unsupported) | unsupported | unsupported | unsupported | unsupported |
| Rust / rustc (unsupported) | unsupported | unsupported | unsupported | unsupported |
| Zig (unsupported) | unsupported | unsupported | unsupported | unsupported |

## Summary

Across the 14 runtime benches, the ratios below are geometric means of per-bench Rey-to-baseline ratios. The C baseline is the per-bench median of GCC and Clang; Go uses its single compiler row. The compile-time-throughput bench is Rey-compiler-specific and is excluded from these runtime comparisons. Per-benchmark compile_s for Rey is carried from the Part A/D result JSON as requested; the other compiled languages use fresh builds pinned to one core, so the compile-time ratios reflect that measurement difference.

- Peak RAM: Rey used less RAM than both Go and C in 9 of 14 runtime benches, including json-ish-parse at 0.11× Go and 0.32× C. Across all benches its geometric-mean ratio was 1.25× of Go and 1.31× of C, driven above 1 by binary-trees, sieve, string-building, quicksort, and mergesort.
- Runtime: Rey's median was 43.27× of Go's and 67.70× of the C baseline. Ratios above 1 mean Rey was slower.
- Compile time: Rey's per-benchmark compile_s was 618.57× of Go's and 289.75× of the C baseline. Ratios above 1 mean Rey took longer to compile.
