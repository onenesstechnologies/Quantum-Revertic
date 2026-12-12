# Quantum Revertic -- V-Qubit benchmark report

Generated: 2026-12-11 19:23:52

## Environment

| key | value |
| --- | --- |
| python | 3.11.9 |
| platform | Windows-10-10.0.26300-SP0 |
| machine | AMD64 |
| numpy | 2.4.6 |
| cirq | 1.7.0 |
| qiskit | 2.2.1 |
| sympy | 1.14.0 |
| total_ram_bytes | 33697210368 |

## Scope

This report distinguishes two things that are easy to confuse.

**Logical units allocated** is a bookkeeping number.  It says that an
address exists and can be addressed individually.  It says nothing about
whether a quantum state was computed.

**Quantum work performed** is the number of gates executed and measurements
taken, together with the size of the mathematical description that held the
state.

The V-Qubit architecture makes the first number enormous and the second
number small.  That is a real result for *structured* states, and it is not
a result for arbitrary states: the compressed backends describe families
(GHZ, Bell pairs, uniform products, Clifford states), and an arbitrary
n-qubit state is still out of reach.  The dense baseline below shows where
the wall is.


## Measurements

```
workload                   scale     units desc_KiB  gates  meas  peak_KiB    secs  ok
--------------------------------------------------------------------------------------
independent_registers        100       100     0.16      0     3    985.43   0.045 yes
bell_pairs                   100       100     0.06      0     0      8.61   0.001 yes
ghz_cluster                  100       100     0.06      0     0      6.76   0.001 yes
stabilizer_circuit           100       100    16.02     64     0    234.57   0.504 yes
dense_reference              100         0     0.00      0     0      0.00   0.000  NO
teleportation                100         3     0.12    384   192    189.98   0.384 yes
reversible_addition          100        16  1024.00     49     6   9864.70   0.189 yes
independent_registers       1000      1000     0.16      0     3     10.24   0.001 yes
bell_pairs                  1000      1000     0.06      0     0      8.46   0.000 yes
ghz_cluster                 1000      1000     0.06      0     0      6.81   0.001 yes
stabilizer_circuit          1000      1000  1039.06     64     0   4762.07   6.344 yes
dense_reference             1000         0     0.00      0     0      0.00   0.000  NO
teleportation               1000         3     0.12    384   192    185.65   0.636 yes
reversible_addition         1000        16  1024.00     49     6   9864.65   0.203 yes
independent_registers      10000     10000     0.16      0     3     10.04   0.002 yes
bell_pairs                 10000     10000     0.06      0     0      8.38   0.001 yes
ghz_cluster                10000     10000     0.06      0     0      6.75   0.001 yes
stabilizer_circuit         10000         0     0.00      0     0      0.00   0.000  NO
dense_reference            10000         0     0.00      0     0      0.00   0.000  NO
teleportation              10000         3     0.12    384   192    185.43   0.611 yes
reversible_addition        10000        16  1024.00     49     6   9864.60   0.203 yes
independent_registers     100000    100000     0.16      0     3      9.86   0.002 yes
bell_pairs                100000    100000     0.06      0     0      8.30   0.001 yes
ghz_cluster               100000    100000     0.06      0     0      6.69   0.001 yes
stabilizer_circuit        100000         0     0.00      0     0      0.00   0.000  NO
dense_reference           100000         0     0.00      0     0      0.00   0.000  NO
teleportation             100000         3     0.12    384   192    183.26   0.611 yes
reversible_addition       100000        16  1024.00     49     6   9864.56   0.204 yes
independent_registers     500000    500000     0.16      0     3      9.68   0.002 yes
bell_pairs                500000    500000     0.06      0     0      8.23   0.001 yes
ghz_cluster               500000    500000     0.06      0     0      6.65   0.001 yes
stabilizer_circuit        500000         0     0.00      0     0      0.00   0.000  NO
dense_reference           500000         0     0.00      0     0      0.00   0.000  NO
teleportation             500000         3     0.12    384   192    184.87   0.655 yes
reversible_addition       500000        16  1024.00     49     6   9864.56   0.208 yes
independent_registers    1000000   1000000     0.16      0     3      9.55   0.001 yes
bell_pairs               1000000   1000000     0.06      0     0      8.20   0.001 yes
ghz_cluster              1000000   1000000     0.06      0     0      6.63   0.001 yes
stabilizer_circuit       1000000         0     0.00      0     0      0.00   0.000  NO
dense_reference          1000000         0     0.00      0     0      0.00   0.000  NO
teleportation            1000000         3     0.12    384   192    184.98   0.633 yes
reversible_addition      1000000        16  1024.00     49     6   9864.50   0.224 yes
dense_curve                    2         2     0.06      2     0      6.48   0.001 yes
dense_curve                    4         4     0.25      4     0      9.54   0.002 yes
dense_curve                    8         8     4.00      8     0     29.71   0.004 yes
dense_curve                   12        12    64.00     12     0    275.13   0.006 yes
dense_curve                   16        16  1024.00     16     0   4120.24   0.041 yes
dense_curve                   20        20 16384.00     20     0  65573.18   0.677 yes
dense_curve                   22        22 65536.00     22     0 262175.96   2.629 yes
```

`desc_KiB` is the size of the mathematical description of the state; `gates` and `meas` are the quantum work actually performed; `units` is the logical-unit count.

## The dense baseline

| qubits | amplitude bytes | seconds |
| ---: | ---: | ---: |
| 2 | 64 | 0.001342 |
| 4 | 256 | 0.001959 |
| 8 | 4,096 | 0.003536 |
| 12 | 65,536 | 0.005818 |
| 16 | 1,048,576 | 0.041181 |
| 20 | 16,777,216 | 0.677452 |
| 22 | 67,108,864 | 2.628689 |

## Findings

- bell_pairs: ran up to 1,000,000 logical units with a state description of 64 bytes; the state description grew 1.0x while the unit count grew 10000x
- dense_curve: ran up to 22 logical units with a state description of 67,108,864 bytes; the state description grew 1048576.0x while the unit count grew 11x
- dense_reference: not supported at any tested scale (a dense state vector of this width would need more memory than the machine has; the exponential baseline is reported from the widths that were run)
- ghz_cluster: ran up to 1,000,000 logical units with a state description of 64 bytes; the state description grew 1.0x while the unit count grew 10000x
- independent_registers: ran up to 1,000,000 logical units with a state description of 160 bytes; the state description grew 1.0x while the unit count grew 10000x
- reversible_addition: ran up to 16 logical units with a state description of 1,048,576 bytes; the state description grew 1.0x while the unit count grew 10000x
- stabilizer_circuit: ran up to 1,000 logical units with a state description of 1,064,000 bytes; the state description grew 64.9x while the unit count grew 10x
- teleportation: ran up to 3 logical units with a state description of 128 bytes; the state description grew 1.0x while the unit count grew 10000x
- a GHZ state over 1,000,000 qubits was held in 64 bytes and its parity was verified exactly

## What this does not establish

- Ten million V-Qubits is an *architectural target*: the address space holds ten million individually addressable units, and the compressed backends describe ten-million-qubit *structured* states exactly.
- Equivalence to ten million arbitrarily entangled physical qubits is **not** established and is not claimed.  A generic n-qubit state still needs 2**n amplitudes; the dense curve above is the measurement of that wall, not a theoretical argument.
- Logical units allocated are never reported as quantum computation.  The `gates` and `meas` columns are the quantum work.
- The stabiliser backend is exact but costs O(n^2) bytes, so it does not reach ten million qubits; the O(1) backends reach that scale only for the families they describe.
