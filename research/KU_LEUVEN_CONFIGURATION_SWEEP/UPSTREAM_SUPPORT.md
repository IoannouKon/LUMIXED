# Static upstream support and adapter design

All five requested points satisfy the pinned source constraints. This is a static support finding; successful elaboration and numerical checks are separate gates, recorded by the detached workflow.

- MatMulTop requires groupSize>=1, N_key>0, M_key>0, bitWidth>0. MatMulController accepts L<=N_key, J<=M_key. All target K are divisible by mu*L; physical N=32 is divisible by J.
- MatMulDatapathSplitted instantiates LUTGenCombV1MuAll(groupSize,8), which has both a mu2 branch and a general mu>=3 branch. It derives table count and sign/index width using LUTGenUtil. No arithmetic source changes are necessary.
- Key widths are 4 (mu2) and 7 (mu4). Indices use radix-three digits (1-w), in activation order. Codes above 4/40 are mirrored around 8/80 and receive the encoded sign flag at bit3/bit6. Zero is index4/40. The absent explicit zero LUT entry returns zero through the upstream MuxLookup default.
- The old adapter's 64-bit total key word fits mu2/L4/J4, but cannot carry the new mu4/L4/J2 point's 56 bits with the old fixed nibble interpretation. The general adapter has four independent 32-bit table key words (J*keyBits<=28) and four 32-bit activation words (mu*8<=32). It introduces no clocks or registers.
- The feeder changes activation strides from 2 to mu and scalar key widths from 4 to derived keyBits. Initialization/drain use the correct zero key on every lane. Retirement schedule, reset/start/done/readout sequence and cycle accounting remain the original matched driver behavior.
- All combinations of ternary group values are round-trip decoded and independently dot-checked in Python. HDL tests exercise exhaustive patterns, signed activation extrema, all-zero weights, odd K, incomplete column tiles and R=1/4. The generalized mu2 wrapper must reproduce complete archived KV output and cycle/traffic counters for both old KU points, for R=1/4.

Unsupported elaborations or failing numerical cases remain in the failure report; they are not silently replaced or excluded to improve comparisons. Failed acceptance prevents automatic push. No new upstream RTL implementation or arithmetic fix is authorized.
