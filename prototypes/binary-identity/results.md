# base vs base-again (unchanged source, forced rebuild of aster-core)
| Section | Size A | Size B | Identical | Differing bytes |
|---|---:|---:|---|---:|
| `.multiboot_header` | 12 | 12 | yes |  |
| `.multiboot2_header` | 56 | 56 | yes |  |
| `.note.Xen` | 0 | 0 | yes |  |
| `.bsp_boot` | 32,806 | 32,806 | yes |  |
| `.ap_boot` | 4,096 | 4,096 | yes |  |
| `.text` | 4,575,447 | 4,575,447 | yes |  |
| `.ex_table` | 64 | 64 | yes |  |
| `.ktest_array` | 0 | 0 | yes |  |
| `.init_array` | 352 | 352 | yes |  |
| `.sensitive_io_ports` | 36 | 36 | yes |  |
| `.rodata` | 717,832 | 717,832 | yes |  |
| `.eh_frame_hdr` | 83,980 | 83,980 | yes |  |
| `.eh_frame` | 481,320 | 481,320 | yes |  |
| `.gcc_except_table` | 0 | 0 | yes |  |
| `.data` | 27,684 | 27,684 | yes |  |
| `.cpu_local_tss` | 104 | 104 | yes |  |
| `.cpu_local` | 1,848 | 1,848 | yes |  |
| `.symtab` | 418,464 | 418,464 | yes |  |
| `.strtab` | 2,195,397 | 2,195,397 | yes |  |
whole file identical: False

# base vs annotated (6 attribute lines, ordinary release build)
| Section | Size A | Size B | Identical | Differing bytes |
|---|---:|---:|---|---:|
| `.multiboot_header` | 12 | 12 | yes |  |
| `.multiboot2_header` | 56 | 56 | yes |  |
| `.note.Xen` | 0 | 0 | yes |  |
| `.bsp_boot` | 32,806 | 32,806 | yes |  |
| `.ap_boot` | 4,096 | 4,096 | yes |  |
| `.text` | 4,575,447 | 4,575,447 | yes |  |
| `.ex_table` | 64 | 64 | yes |  |
| `.ktest_array` | 0 | 0 | yes |  |
| `.init_array` | 352 | 352 | yes |  |
| `.sensitive_io_ports` | 36 | 36 | yes |  |
| `.rodata` | 717,832 | 717,832 | **no** | 3 |
| `.eh_frame_hdr` | 83,980 | 83,980 | yes |  |
| `.eh_frame` | 481,320 | 481,320 | yes |  |
| `.gcc_except_table` | 0 | 0 | yes |  |
| `.data` | 27,684 | 27,684 | yes |  |
| `.cpu_local_tss` | 104 | 104 | yes |  |
| `.cpu_local` | 1,848 | 1,848 | yes |  |
| `.symtab` | 418,464 | 418,464 | **no** | 17826 |
| `.strtab` | 2,195,397 | 2,195,736 | **no** | size differs |
whole file identical: False

# base vs annotated, both built with -Zlocation-detail=none
| Section | Size A | Size B | Identical | Differing bytes |
|---|---:|---:|---|---:|
| `.multiboot_header` | 12 | 12 | yes |  |
| `.multiboot2_header` | 56 | 56 | yes |  |
| `.note.Xen` | 0 | 0 | yes |  |
| `.bsp_boot` | 32,806 | 32,806 | yes |  |
| `.ap_boot` | 4,096 | 4,096 | yes |  |
| `.text` | 4,533,047 | 4,533,047 | yes |  |
| `.ex_table` | 64 | 64 | yes |  |
| `.ktest_array` | 0 | 0 | yes |  |
| `.init_array` | 352 | 352 | yes |  |
| `.sensitive_io_ports` | 36 | 36 | yes |  |
| `.rodata` | 491,665 | 491,665 | yes |  |
| `.eh_frame_hdr` | 83,260 | 83,260 | yes |  |
| `.eh_frame` | 478,440 | 478,440 | yes |  |
| `.gcc_except_table` | 0 | 0 | yes |  |
| `.data` | 27,684 | 27,684 | yes |  |
| `.cpu_local_tss` | 104 | 104 | yes |  |
| `.cpu_local` | 1,848 | 1,848 | yes |  |
| `.symtab` | 372,312 | 372,312 | yes |  |
| `.strtab` | 2,062,747 | 2,062,747 | yes |  |
whole file identical: False

# annotated vs annotated + one attribute line above a function containing log statements (both -Zlocation-detail=none)
| Section | Size A | Size B | Identical | Differing bytes |
|---|---:|---:|---|---:|
| `.multiboot_header` | 12 | 12 | yes |  |
| `.multiboot2_header` | 56 | 56 | yes |  |
| `.note.Xen` | 0 | 0 | yes |  |
| `.bsp_boot` | 32,806 | 32,806 | yes |  |
| `.ap_boot` | 4,096 | 4,096 | yes |  |
| `.text` | 4,533,047 | 4,533,047 | **no** | 12 |
| `.ex_table` | 64 | 64 | yes |  |
| `.ktest_array` | 0 | 0 | yes |  |
| `.init_array` | 352 | 352 | yes |  |
| `.sensitive_io_ports` | 36 | 36 | yes |  |
| `.rodata` | 491,665 | 491,665 | yes |  |
| `.eh_frame_hdr` | 83,260 | 83,260 | yes |  |
| `.eh_frame` | 478,440 | 478,440 | yes |  |
| `.gcc_except_table` | 0 | 0 | yes |  |
| `.data` | 27,684 | 27,684 | yes |  |
| `.cpu_local_tss` | 104 | 104 | yes |  |
| `.cpu_local` | 1,848 | 1,848 | yes |  |
| `.symtab` | 372,312 | 372,312 | **no** | 14482 |
| `.strtab` | 2,062,747 | 2,062,512 | **no** | size differs |
whole file identical: False
