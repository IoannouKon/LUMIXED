# Rounded Rocket projection cycles

| B/RF/YS | Scaling | W8 cycles | W4 cycles | W2 cycles |
|---|---|---:|---:|---:|
| 4/4/4 | OFF | 469,879,312 | 112,962,976 | 112,520,016 |
| 4/4/4 | ON | 476,766,220 | 119,266,980 | 115,707,732 |
| 8/4/4 | OFF | 293,939,296 | 70,789,208 | 57,398,068 |
| 8/4/4 | ON | 260,308,804 | 77,950,712 | 60,584,608 |
| 8/8/2 | OFF | 355,758,844 | 118,309,548 | 112,584,556 |
| 8/8/2 | ON | 364,074,956 | 124,766,992 | 115,746,736 |
| 16/4/2 | OFF | 372,953,448 | 109,659,116 | 58,869,944 |
| 16/4/2 | ON | 385,167,888 | 116,449,144 | 62,094,480 |

196 weighted calls, R4, ID8; controller-active counters in one Rocket memory environment. These are not end-to-end inference or host invocation cycles. Stage weighting is 28Q+56KV+28O+56Gate/Up+28Down. Logical work is 1,761,607,680 MACs. Counter load_w overlaps selection: total uses load_x+generate_brams+load_w_and_select+store_o.
