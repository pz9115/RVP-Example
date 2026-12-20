#!/usr/bin/env python3
"""Check both bundled GCCs against a local riscv-p-spec checkout."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

from demo_config import ROOT, configuration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec_root", type=Path, help="path to riscv-p-spec")
    args = parser.parse_args()
    spec = ROOT / "docs/spec/P-ext-intrinsics.adoc"
    if spec.read_bytes() != (args.spec_root / spec.name).read_bytes():
        sys.exit("P-ext-intrinsics.adoc differs from the supplied spec; sync it first.")
    tester = args.spec_root / "intrinsic-utils/api_tester.py"
    previous = None
    for xlen in (32, 64):
        config = configuration(xlen, "hardware")
        cc = ROOT / config["toolchain_directory"] / "bin" / (config["target"] + "-gcc")
        inc = subprocess.check_output([cc, "-print-file-name=include"], text=True).strip()
        header = (Path(inc) / "riscv_packed_simd.h").read_bytes()
        if previous is not None and previous != header:
            sys.exit("RV32 and RV64 riscv_packed_simd.h differ; update both toolchains.")
        previous = header
        arch, abi = config["kernel_arch"], config["abi"]
        for name in ("packed-result-types", "packed-loads-const"):
            subprocess.run([cc, f"-march={arch}", f"-mabi={abi}", "-Werror", "-O2",
                            "-std=gnu11", "-c", "-o", "/dev/null",
                            ROOT / "scripts/tests" / f"{name}.c"], check=True)
        with tempfile.TemporaryDirectory(prefix=f"rvp-api-{xlen}-") as out:
            subprocess.run([sys.executable, "-B", tester, "--spec", spec, "--cc", cc,
                            "--march", arch, "--mabi", abi, "-j", "4",
                            "-o", out, "--", "-Werror"], check=True)


if __name__ == "__main__":
    main()
