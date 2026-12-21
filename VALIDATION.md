# Validation

The image and DSP matrices were rerun on 2026-12-21 with the bundled
[GCC revision 8a7bffb57a8](https://github.com/ruyisdk/riscv-gcc/commit/8a7bffb57a885832e54266ab50d61fd07ea33cb5)
and the v4 P emulators. Both RV32 slide decks use the updated measurements.
Host: Ubuntu 24.04.2, glibc 2.39, WSL2. Components: GCC 16.1.0,
Binutils 2.47, glibc 2.43 and QEMU 11.1.50, with P draft 0.6 support.

Measurements cover executed guest instructions, kernel text bytes and static
frames. QEMU elapsed times are diagnostic; hardware timing has not been measured.

## Intrinsic API and compiler checks (2026-12-21)

The bundled draft matches `riscv/riscv-p-spec` at `ee52f92b0ebd`. The
[API check](docs/BUILD.md#keep-the-intrinsic-api-in-sync) passes 971 tests
on RV32 (20 RV64-only tests skipped) and 991 on RV64, with warnings as
errors. These are compile-only tests, not ISA conformance results.

For `__riscv_pm2add_i32x2` and `__riscv_pm2sub_x_i32x2`, disassembly
shows two instances of `pm2add.h` or `pm2sub.hx` on RV32 and one on RV64.
Both results matched a scalar reference for 49 input pairs on each QEMU,
with and without LTO. Both installed headers are byte-for-byte identical
to the pinned GCC header, including the const-qualified packed loads.

The RV32 compiler passes the GCC cases `extend-pair-rv32.c`,
`remat-pair-rv32.c` and `mulh-late-rv32.c`. On both targets the
`packed-sad-const.c` test retains four SAD calls in the optimized tree
and emits four `pabdsumu.b` instructions.

Of the GCC P runtime tests, 43 passed on RV32 ILP32 and 53 on RV64 LP64D.
One additional RV32 test, `packed-sad-zero-rtl-run.c`, hard-codes the
floating-point register `fa0` in its RTL. It passed separately with
RV32GCP/ILP32D and a libc-free entry point, not the soft-float demo ABI.

## Image SAD matrix and correctness

All **12 configurations** pass: RV32/RV64 × hardware/strict alignment ×
O2/O3/Os. Each configuration passes:

- **82,640 C checks**, including arbitrary offsets, row strides, tails,
  guard pages, empty images and a SAD exceeding `UINT32_MAX`.
- **289 independently recomputed image costs**; shift `(5, -3)`, SAD zero.
- Two identical instruction traces per kernel and input layout.
- Scalar execution with P disabled; packed execution fails with SIGILL.
- The image oracle rejects a corrupted input.

RV32 additionally passes seven 64-bit addition carry/high-word/wrap cases
per build. The pinned GCC revision includes the RV32 wide-add fix; no
additional backend patch is needed.

RV32 demo runs disable F, D, V and Zfa in QEMU. The runtime uses RV32IMAC/ILP32;
the kernels need RV32IMC, Zba/Zbb and, for the intrinsic variant, P.
RV64 retains its RV64GC/LP64D runtime. Neither kernel uses FP or RVV instructions.

## Executed guest instructions

One 16×16 kernel call, including return. Aligned and unaligned inputs contain
the same logical pixels; every trace has SAD **22,364**.
Both kernels use `-mtune=size`, without LTO or automatic vectorization.

| Target | Policy | Optimization | Scalar, either layout | P aligned | P unaligned |
| --- | --- | --- | ---: | ---: | ---: |
| RV32 | Hardware | O2 / O3 | 2,955 | 654 | 654 |
| RV32 | Hardware | Os | 3,334 | 828 | 828 |
| RV32 | Strict | O2 / O3 | 2,955 | 744 | 1,896 |
| RV32 | Strict | Os | 3,334 | 798 | 1,998 |
| RV64 | Hardware | O2 / O3 | 2,189 | 438 | 438 |
| RV64 | Hardware | Os | 2,552 | 503 | 503 |
| RV64 | Strict | O2 / O3 | 2,189 | 565 | 1,877 |
| RV64 | Strict | Os | 2,552 | 503 | 1,911 |

Each P call executes 64 packed SAD instructions on RV32 or 32 on RV64.
Hardware-mode traces contain native word loads and no byte-load fallback.

## Kernel footprint

O2 and O3 give the same sizes and frames in this example.

| Target | Policy | Optimization | Scalar / P text bytes | Scalar / P static frame bytes |
| --- | --- | --- | ---: | ---: |
| RV32 | Hardware | O2 / O3 | 108 / 216 | 0 / 32 |
| RV32 | Hardware | Os | 102 / 132 | 16 / 16 |
| RV32 | Strict | O2 / O3 | 108 / 412 | 0 / 48 |
| RV32 | Strict | Os | 102 / 294 | 16 / 16 |
| RV64 | Hardware | O2 / O3 | 98 / 178 | 16 / 32 |
| RV64 | Hardware | Os | 92 / 114 | 16 / 0 |
| RV64 | Strict | O2 / O3 | 98 / 470 | 16 / 96 |
| RV64 | Strict | Os | 92 / 354 | 16 / 0 |

Frames come from GCC `-fstack-usage` for the kernel functions.

## Alignment checks

A libc-free probe links the actual measured kernel objects. Each successful
run checks **1,602 cases**: widths 0–24, all input offsets 0–7 and empty images.

- Scalar passes with QEMU misaligned access support disabled.
- Both P variants pass with support enabled.
- Strict P passes with support disabled.
- Hardware-mode P raises the expected SIGBUS with support disabled.

## Tools and tutorial

- GCC and libgcc were rebuilt for both targets, retaining the existing
  Binutils, glibc sysroots and QEMU user emulators.
- Both toolchains pass relocated-prefix tests in an empty environment,
  with compiler helpers, target headers and target libraries resolving locally.
- The notebook's code cells pass headlessly for both architectures and both
  alignment policies; its saved image preview is from RV32 hardware mode.
- Invalid configuration, failed-build and timeout controls check that failed
  reruns do not retain an earlier success report.
- Eight runner tests and nine notebook-state tests pass. Notebook displays
  reject stale results after a failed run or a change of target, alignment,
  optimization or output directory.
- The six-slide RV32 PPTX passes ZIP, XML and relationship checks; every PDF
  page has been visually checked. The PDF uses the shared slide layout, not
  a PowerPoint/Impress round-trip. Both charts use the current matrix.

Reproduce with `XLEN=32 bash scripts/acceptance.sh` and `XLEN=64 bash
scripts/acceptance.sh`. Reports and traces are generated in
`build/acceptance-rv<XLEN>/<policy>/<optimization>/`.

## Q15 dot product and FIR

All **12 DSP configurations** pass: RV32/RV64 × hardware/strict × O2/O3/Os.
Every configuration passes **110,597 C checks**, an independent Python
reference for the dot/FIR demo and all repeated trace fixtures, P-disabled
controls, and a libc-free alignment probe using the measured kernel objects.

The checks cover full-range Q15 inputs, exact signed 64-bit sums, rounding
ties and clamp boundaries, non-symmetric coefficients, nonzero history,
streaming chunks, input/output canaries and guard-page tails. Each successful
alignment-probe run makes 1,154 kernel calls. Strict P passes with misaligned
loads disabled; hardware-mode P raises the expected SIGBUS. Scalar runs with
P disabled, while each P workload raises the expected SIGILL.

Twenty host-only report/oracle tests pass. A separate scalar-only host build
with `-fsanitize=undefined -fno-sanitize-recover=all` passes **56,324 checks**.
The DSP notebook also passes headlessly on RV32/RV64 with both alignment
policies. Twelve notebook-state tests cover configuration changes and failed reruns.
All three DSP slide pages pass visual review and PPTX structure checks.

### DSP guest instructions

One dot call has 1,024 terms. One FIR call produces 64 outputs with 32 taps,
including final rounding and clamping. Data preparation and the harness are
outside the measured symbols; out-of-line calls are rejected. Two traces
must match, and every logical input is checked across layouts and kernels.

Each table entry is **scalar / P base-aligned / P base-offset**. The offset is
one 16-bit sample. For FIR, even base-aligned buffers have misaligned sliding
windows.

| Target | Policy | Optimization | Dot instructions | FIR instructions |
| --- | --- | --- | ---: | ---: |
| RV32 | Hardware | O2 | 12,295 / 3,596 / 3,596 | 27,985 / 8,535 / 8,535 |
| RV32 | Hardware | O3 | 12,295 / 3,596 / 3,596 | 27,985 / 8,472 / 8,472 |
| RV32 | Hardware | Os | 14,344 / 4,617 / 4,617 | 28,393 / 10,941 / 10,941 |
| RV32 | Strict | O2 | 12,295 / 3,599 / 12,821 | 27,985 / 17,955 / 27,171 |
| RV32 | Strict | O3 | 12,295 / 3,599 / 12,821 | 27,985 / 17,892 / 27,108 |
| RV32 | Strict | Os | 14,344 / 4,619 / 13,325 | 28,393 / 19,773 / 28,541 |
| RV64 | Hardware | O2 | 7,173 / 1,804 / 1,804 | 17,259 / 4,688 / 4,688 |
| RV64 | Hardware | O3 | 7,173 / 1,804 / 1,804 | 17,259 / 4,625 / 4,625 |
| RV64 | Hardware | Os | 9,222 / 2,313 / 2,313 | 17,509 / 5,864 / 5,864 |
| RV64 | Strict | O2 | 7,173 / 1,807 / 12,567 | 17,259 / 21,024 / 26,400 |
| RV64 | Strict | O3 | 7,173 / 1,807 / 12,567 | 17,259 / 20,961 / 26,337 |
| RV64 | Strict | Os | 9,222 / 2,315 / 12,813 | 17,509 / 21,769 / 27,048 |

Strict split-load fallback can cost more instructions than the scalar kernel.
Hardware-supported misaligned loads are the primary example configuration.

### DSP kernel footprint

Hardware mode, O3; scalar / P:

| Target | Kernel | Text bytes | Static frame bytes |
| --- | --- | ---: | ---: |
| RV32 | Dot | 58 / 96 | 0 / 0 |
| RV32 | FIR | 266 / 226 | 16 / 16 |
| RV64 | Dot | 38 / 90 | 0 / 0 |
| RV64 | FIR | 200 / 176 | 0 / 16 |

Reproduce with `XLEN=32 bash
scripts/acceptance-dsp.sh` and `XLEN=64 bash scripts/acceptance-dsp.sh`.
Outputs are under `build/acceptance-dsp-rv<XLEN>/<policy>/<optimization>/`.

## Earlier RV64 measurements

The October RV64 slides and chart retain their earlier compiler tuning and
input layout. The tables above use identical pixels across alignments.
