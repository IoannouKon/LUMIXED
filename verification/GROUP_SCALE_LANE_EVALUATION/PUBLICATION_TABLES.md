# Weighted 196-projection comparison

| Scaling/FMA lanes | W | Weighted cycles | Delta cycles vs 4 | Overhead |
|---:|---|---:|---:|---:|
| 4 | W8 | 260,308,804 | +0 | +0.000% |
| 4 | W4 | 77,950,712 | +0 | +0.000% |
| 4 | W2 | 60,584,608 | +0 | +0.000% |
| 2 | W8 | 258,886,152 | -1,422,652 | -0.547% |
| 2 | W4 | 77,933,800 | -16,912 | -0.022% |
| 2 | W2 | 60,583,964 | -644 | -0.001% |
| 1 | W8 | 452,311,608 | +192,002,804 | +73.760% |
| 1 | W4 | 77,951,580 | +868 | +0.001% |
| 1 | W2 | 60,587,128 | +2,520 | +0.004% |

R4, B8/RF4/YS4/ID8, FP32 inputs/outputs, deferred FP16 group scales and rounded accumulation. 28Q+56KV+28O+56Gate/Up+28Down =196 calls, 1,761,607,680 logical MACs. Positive overhead means more cycles.
