.section .text.init
.global _start
_start:
 .option push
 .option norelax
 la gp,__global_pointer$
 .option pop
 li sp,0x87fff000
 li t0,0x1e000
 csrs mstatus,t0
 la t0,__bss_start
 la t1,__bss_end
1: bgeu t0,t1,2f
 sd zero,0(t0)
 addi t0,t0,8
 j 1b
2: call main
 slli a0,a0,1
 ori a0,a0,1
 la t0,tohost
 sd a0,0(t0)
3: j 3b
.section .htif,"aw",@progbits
.balign 64
.global tohost
tohost: .dword 0
.balign 64
.global fromhost
fromhost: .dword 0
