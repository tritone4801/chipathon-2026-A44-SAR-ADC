# Electrical evidence for I24, K10 and C32

These [saved simulations](results/electrical/source.json) used the measured C32 slot
before the standard-cell name changes. The [mask comparison](results/normalization.json)
links that stream to the publication files. No circuit simulations were run during
publication. Re-extraction can generate different instance identifiers, so a new
mismatch assignment cannot be assumed to reproduce the same draws.

## Nominal interconnect

The A6/W9 comparison used ngspice 46, nominal interconnect, 305 equivalent
resistance networks and a 1 fF coupling threshold. The [case ledger](results/electrical/cases.csv)
contains 107 static sequences and four dynamic sequences. A numerical retry
of `W2_SS_T128` added collinear supply breakpoints without changing the waveform
or solver settings.

| Corner | C32 frames on time | C32 minimum margin | A6/W9 wrong targets | C32 wrong targets |
| --- | ---: | ---: | ---: | ---: |
| TT | 117/117 | 75.948 ns | 3/77 | 14/77 |
| SS | 119/119 | 1.197 ns | 5/79 | 19/79 |

[Frame data](results/electrical/paired_frames.csv) use `old` for A6/W9 and `new` for C32.
Only the 156 designated, valid target frames enter the code comparison.
All 33 C32 errors move one count toward midscale. Of the 156 paired targets,
120 were correct in both, 28 became incorrect, 5 were incorrect in both
and 3 became correct.

| Ideal → board word, hex | TT | SS | Signed LSB |
| --- | ---: | ---: | ---: |
| 00 → 01 | 5 | 5 | +1 |
| 01 → 02 | 1 | 1 | +1 |
| 2A → 2B | 2 | 2 | +1 |
| 3F → 40 | 0 | 2 | +1 |
| D5 → D4 | 2 | 5 | −1 |
| FE → FD | 1 | 1 | −1 |
| FF → FE | 3 | 3 | −1 |

The table compares the ideal and observed words **within one frame**.
For example, 3F → 40 changes seven binary digits but moves only one code.
The targeted cases include full-scale endpoints and code centers as well as
near-transition inputs. These data do not bound all input voltages or isolate
the effect of parasitic capacitance. I24, K10 and the CDAC routes all changed.

The [hold-window screen](results/electrical/paired_hold.csv) gave 325/336 passes for
C32 and 324/336 for A6/W9. The [dynamic screen](results/electrical/paired_dynamic.csv)
used sample 088 and seed 1088 with the mapping rebuilt for each design.
All four C32 runs met the protocol on 20/20 frames. LS16 fits the time-domain
record. The short sequences cannot establish full spectral performance.

| Case | A6/W9 LS16 (dB) | C32 LS16 (dB) |
| --- | ---: | ---: |
| TT LOW | Unscored, protocol 18/20 | 46.865 |
| TT NEAR | 48.767 | 47.117 |
| SS LOW | 49.847 | 47.205 |
| SS NEAR | 48.573 | 49.383 |

## Separate timing stress test

The [W2_SS_T128 control](results/electrical/W2_SS_T128.csv) uses 309 equivalent
resistance networks. The regular C32R run delivered valid words for all three
frames. C32H with high resistance and high capacitance missed the 500 ns
deadline in all three. Its first eighth clock arrived at 513.82 ns.
An invalid read has no fresh code to score. Keep these records separate from
the nominal 305-network screen. Post-fill timing and accuracy remain unqualified.
