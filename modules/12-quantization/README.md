# Module 12: INT8 quantization kernels, scales, requantize, SQNR

```mermaid
flowchart LR
  f[float weights and activations]:::a -->|scale = max / 127| q[int8 values]:::b
  q -->|int32 accumulate| acc[dot product]:::c
  acc -->|multiplier m, shift| rq[requantize to int8]:::d
  rq --> out[next layer]:::b
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
An integer core cannot hold float weights, so each tensor becomes int8 values plus one float scale: `real = scale * q`. Symmetric quantization uses `q` in [-127, 127] and no zero point, so negating a value never overflows (-128 has no positive twin). The inner loop multiplies int8 by int8 and adds into int32, because a 64-element dot of 100s needs 20 bits. The int32 result goes back to int8 by multiplying with `scale_w * scale_x / scale_out`, which an integer core stores as a Q31 multiplier and a shift, not a float. Use a 64-bit product for that multiply, or it wraps.

One scale per tensor is cheap but a single large row sets the step for everyone. One scale per output row (per-channel) costs one multiplier per row and keeps small rows accurate. The demo measures it: same weights, row magnitudes 0.05 to 2.0.

**Memory aid:** **SCALE**: **S**ymmetric range, **C**lamp after round, **A**ccumulate in int32, **L**et the multiplier be fixed point, **E**xpect the largest row to set the step.

## Run it
`gcc -Imodules/12-quantization modules/12-quantization/demo.c modules/12-quantization/solution/impl.c -lm -o demo && ./demo`

Expected output:

```
weights: 8 x 64, row magnitude 0.05 to 2.00
per-tensor scale 0.01555: weight SQNR 44.0 dB, output SQNR 41.4 dB
per-row scales:        weight SQNR 48.3 dB, output SQNR 41.2 dB
row 0 weights only:    per-tensor 16.4 dB, per-row 48.6 dB
output step 0.075 is the limit on both output numbers
```

The small row loses 32 dB under one shared scale. The whole-matrix number hides it because the large rows dominate the energy. The output numbers match because the int8 output step (0.075) is coarser than either weight error: per-row weights only pay off when the next stage keeps enough bits.

## Your turn (deliberately broken)
Fix `q_sat8`, `q_scale`, `q_quantize`, `q_dot`, `q_multiplier`, `q_requant` and `q_sqnr_db`. The test hits the classic mistakes: a cast that wraps 200 to -56, truncation instead of rounding, an int8 accumulator, a 32-bit product in requantize, and -128 leaking out.

```
modules/check.sh 12             # grades your fix
modules/check.sh 12 solution    # the reference, try not to peek
```

## Interview questions
**Q: Why [-127, 127] and not [-128, 127]?**
Symmetric range means no zero point and `-q` is always valid. -128 would overflow on negate and make the scale asymmetric by one step.

**Q: Why accumulate in int32?**
Each product is up to 16129 (127 squared). Two of them already pass int16. A layer with 4096 inputs needs about 26 bits, so int32 is the smallest safe type.

**Q: Per-tensor or per-channel?**
Per-channel for weights when row magnitudes differ, because the largest row sets the step for the whole tensor. Activations stay per-tensor since a per-channel activation scale cannot be folded into the integer matmul.

**Q: How do you apply a float scale on a core with no FPU?**
Decompose it as `m * 2^-(31+shift)` with `m` in Q31, multiply in 64 bits, add half, shift. That is what `q_multiplier` and `q_requant` do.

**Q: SQNR went up but accuracy did not. Why?**
SQNR is average error energy. Accuracy depends on which values move: an outlier channel or the final logits can matter more than the mean. Always check the task metric next to SQNR.

## Why this matters in firmware CI/CD
A quantized kernel passes a "runs without crashing" test with wrong numbers. This module's checks are the cheap regression gate: bit-exact int32 sums, a requantize tie-break test, and an SQNR floor. [build-board](https://github.com/gerardrecinto/build-board) gates ML latency and throughput regressions the same way, so a faster kernel that lost accuracy fails on the number, not on a customer.
