# Figure captions

1. **Weighted ID8 versus ID16 cycles.** Same firmware and operands, R4, each precision/mode evaluated over 196 weighted projection calls. Shared vertical scale; lower bars indicate fewer controller-active cycles. No frequency or energy improvement is implied.
2. **Per-projection cycle reduction.** Percent reduction relative to ID8. Positive values favour ID16; negative values preserve regressions. Every one of the 60 projections is shown.
3. **ID16 reservation occupancy.** Per-geometry distributions, separately for scaling OFF/ON, pooling W8/W4/W2 with 196 weighted calls per precision. Reservations include buffered returned responses and all observed nonidle states, including initialization/drain. The vertical line marks the old capacity of eight; this plot is not a network-inflight histogram or a particular model's precision mixture.
