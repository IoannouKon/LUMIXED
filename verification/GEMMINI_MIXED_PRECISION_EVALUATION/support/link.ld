OUTPUT_ARCH("riscv")
ENTRY(_start)
SECTIONS {
 . = 0x80000000;
 .text : { *(.text.init) *(.text .text.*) }
 .rodata : ALIGN(64) { *(.rodata .rodata.*) }
 .htif : ALIGN(64) { *(.htif) }
 .data : ALIGN(64) { *(.data .data.*) }
 .sdata : ALIGN(8) { PROVIDE(__global_pointer$ = . + 0x800); *(.sdata .sdata.*) }
 .bss : ALIGN(64) { __bss_start = .; *(.sbss .sbss.* .bss .bss.* COMMON); . = ALIGN(8); __bss_end = .; }
 /DISCARD/ : { *(.comment .note.GNU-stack) }
}
