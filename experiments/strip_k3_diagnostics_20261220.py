#!/usr/bin/env python3
"""Remove only V41 pi-continuation K3 measurement instrumentation.
Run inside an already materialized historical shared/sham source tree.
Fail closed on any unexpected anchor or mode.
"""
from pathlib import Path
import sys

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"unexpected diagnostic anchor count: {text.count(old)}: {old!r}")
    return text.replace(old, new, 1)

def main(mode):
    if mode not in ("shared", "sham"):
        raise SystemExit("expected shared or sham")
    infer = Path("src/infer.rs")
    main = Path("src/main.rs")
    s = infer.read_text()
    m = main.read_text()
    s = replace_once(s, """use std::sync::atomic::{AtomicU64, Ordering};
pub static V41_K3_OPP: AtomicU64 = AtomicU64::new(0);
pub static V41_K3_BYPASS: AtomicU64 = AtomicU64::new(0);
""", "")
    block = """            if v41_k3_direct {
                V41_K3_OPP.fetch_add(1, Ordering::Relaxed);
"""
    if mode == "shared":
        block += "                V41_K3_BYPASS.fetch_add(1, Ordering::Relaxed);\n"
    block += "            }\n"
    s = replace_once(s, block, "")
    guard = "            let fty_f = if direct_pi || v41_k3_direct { fty } else { self.force_all(depth, fty) };\n" if mode == "shared" else "            let fty_f = if direct_pi { fty } else { self.force_all(depth, fty) };\n"
    if s.count(guard) != 1 or s.count("let v41_k3_direct = v41_seen_first && matches!(fty, Value::Pi { .. });") != 1:
        raise SystemExit("K3 semantic guard does not match historical materializer")
    m = replace_once(m, """use sokonanoda::infer::{V41_K3_OPP, V41_K3_BYPASS};
use std::sync::atomic::Ordering;
""", "")
    m = replace_once(m, f"""    eprintln!(
        "MSI_V41_K3 mode={mode} opportunities={{}} bypasses={{}}",
        V41_K3_OPP.load(Ordering::Relaxed),
        V41_K3_BYPASS.load(Ordering::Relaxed),
    );
""", "")
    if "V41_K3_" in s or "V41_K3_" in m or "MSI_V41_K3" in m:
        raise SystemExit("K3 diagnostic residue")
    infer.write_text(s)
    main.write_text(m)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: strip_k3_diagnostics.py shared|sham")
    main(sys.argv[1])
