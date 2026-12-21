# Build the tools

Prebuilt tools are included for x86_64 Linux. Building is optional; the normal
runner uses the binaries in `toolchain-rv32/`, `toolchain/` and `qemu/`.

Use GCC, Binutils and QEMU sources with the P draft 0.6 implementation.

## Sources

Prepare this layout, or set `SOURCE_ROOT` to an equivalent directory:

```text
sources/
  binutils/
  gcc/
  glibc/
  qemu/                  Including required subprojects
  linux-headers/include/ Exported Linux UAPI headers
```

Sources are local dependencies, not tracked in this example repository.
Both bundled compilers use [ruyisdk/riscv-gcc f71bfd58ec8](https://github.com/ruyisdk/riscv-gcc/commit/f71bfd58ec86e8b5c46943e23dde748571d4f3c4)
from `p-rebase`. See `VERSION.json` for the exact revisions. To reuse the other
sources with a separate GCC checkout, set `GCC_SOURCE` before building:

```bash
export GCC_SOURCE=/path/to/riscv-gcc
git -C "$GCC_SOURCE" rev-parse HEAD
```

For Git checkouts the build includes the short GCC revision in the version
string. The bundled revision already handles RV32 64-bit addition correctly.
For older snapshots, the recipe applies `patches/rv32-wide-add.patch` to
a private source copy if needed. It never patches the original sources.

Both bundled GCC headers use result-type names for packed absolute values,
absolute differences and horizontal products, including the Q15 dot product.
These names are part of the pinned GCC revision. For example,
`__riscv_pm2add_i32x2` takes two `int16x4_t` operands; the form taking two
`int32x2_t` operands and returning `int64_t` is `__riscv_pm2add_i64`.
The build uses `patches/packed-result-types.patch` only for older headers
that fail the result-type checks.

The only header patch needed for the pinned revision is
`patches/packed-loads-const.patch`. Packed loads accept pointers to read-only
data; stores still require writable memory. To check this patch against
a GCC source tree, run `git apply --check --directory=gcc/config/riscv`
with the absolute path to the patch from the GCC repository root.

## Keep the intrinsic API in sync

When updating GCC or the P draft, update both installed headers, the
rebuild patches, the copy of `P-ext-intrinsics.adoc` and the source
revisions in `VERSION.json` together. Use a trusted riscv-p-spec checkout
at the intended revision, including its `intrinsic-utils` directory:

```bash
python3 scripts/check-intrinsics.py /path/to/riscv-p-spec
```

This checks that the draft matches the checkout and both toolchains ship
the same header. It then compiles the type probes and runs the draft's
compile-only API tests for RV32 and RV64. Run the application acceptance
matrices below to test generated code under QEMU.

## Build

Host tools: GCC/G++, Make, patch, flex, bison, texinfo, gawk, Python, Ninja and
pkg-config. Development libraries: GLib, GMP, MPFR, MPC, zlib and zstd.
QEMU subprojects and Python dependencies must already be available; automatic
downloads are disabled.

Use fresh build directories and intentionally selected installation paths:

```bash
XLEN=32 bash scripts/build-toolchain.sh
XLEN=64 bash scripts/build-toolchain.sh
```

RV32 installs to `toolchain-rv32/`: RV32IMAC, ILP32, no floating-point
extensions. RV64 installs to `toolchain/`: RV64GC, LP64D. Each includes a
matching libgcc and glibc sysroot. Do not mix RV32 ILP32 and ILP32D libraries.

The bundled emulators use the [November 19 P v4 series](https://lists.nongnu.org/archive/html/qemu-riscv/2026-11/msg00671.html)
and a local fix for RV32 widening left shifts. To rebuild from a checkout
with v4 applied, run these commands from the example repository. Skip the
`git apply` step if that checkout already contains the widening fix.

```bash
export QEMU_SOURCE=/path/to/qemu-with-p-v4
git -C "$QEMU_SOURCE" apply "$PWD/patches/qemu-rv32-widen-shift.patch"
bash scripts/build-qemu.sh
```

QEMU builds both RV32 and RV64 Linux-user emulators. The scripts use two jobs
and a 3 GiB per-process address-space limit. Set `JOBS=1` on constrained hosts.
The toolchain recipe also permits `JOBS=3` or `JOBS=4`; use these only with
enough memory for concurrent compiler processes.
Build the components sequentially when memory is limited.

`BUILD_ROOT`, `QEMU_BUILD_ROOT`, `PREFIX` and `QEMU_PREFIX` select alternate
build/install paths. The demo runner expects the installation directories
listed above inside the project.

## Run variants

```bash
python3 scripts/check-host.py --xlen 32
XLEN=32 ALIGNMENT=hardware bash scripts/present.sh
XLEN=32 ALIGNMENT=strict bash scripts/present.sh
XLEN=64 ALIGNMENT=hardware bash scripts/present.sh
OUT="$PWD/build/custom-rv32-O2" XLEN=32 OPTFLAGS=-O2 bash scripts/present.sh
```

Use `ALIGNMENT=hardware|strict`, not a standalone `ALIGNFLAGS` override:
the compiler option and the C kernel's load path must agree. Both kernels use
the same `-mtune=size` cost model.

Unset external compiler search variables such as `GCC_EXEC_PREFIX`,
`COMPILER_PATH`, `LIBRARY_PATH` and `CPATH`. Use paths without whitespace.

```bash
XLEN=32 bash scripts/acceptance.sh
XLEN=64 bash scripts/acceptance.sh
```

Each command covers O2/O3/Os and both alignment policies, with negative
controls and a libc-free alignment test. Programs are static and single-threaded.

## Notebook images

To refresh the saved notebook preview from validated output:

```bash
python3 scripts/update-notebook-images.py build/rv32-hardware
```

Refreshing requires ImageMagick. Viewing the notebook does not.

## Presentation slides

Generate the current six-slide RV32 deck from a complete validation matrix:

```bash
XLEN=32 OUT="$PWD/build/slide-matrix/rv32" bash scripts/acceptance.sh
XLEN=64 OUT="$PWD/build/slide-matrix/rv64" bash scripts/acceptance.sh
/usr/bin/python3 scripts/build-slides.py --results build/slide-matrix \
  --output-dir build/slides
```

The default generator uses Python, Matplotlib and Pillow, and reuses the
earlier deck's master/theme. Text and bars in the new PPTX remain editable.
The PDF renders the same layout; it is not a PowerPoint/Impress round-trip.
Use `--check-only` to validate input reports without producing slides.

The Q15 DSP deck uses the two hardware-mode O3 results:

```bash
XLEN=32 OUT_BASE="$PWD/build/dsp-matrix/rv32" bash scripts/acceptance-dsp.sh
XLEN=64 OUT_BASE="$PWD/build/dsp-matrix/rv64" bash scripts/acceptance-dsp.sh
/usr/bin/python3 scripts/build-dsp-slides.py \
  --rv32 build/dsp-matrix/rv32/hardware/O3 \
  --rv64 build/dsp-matrix/rv64/hardware/O3 --output-dir build/dsp-slides
```

This produces a three-page PPTX/PDF, an SVG signal/count chart, and the source
measurements. The FIR signal and bars are editable PowerPoint shapes.
