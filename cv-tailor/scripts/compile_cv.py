#!/usr/bin/env python3
"""Compile a LaTeX CV to PDF and verify page budget, warnings, and ATS text extraction."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ENGINE_ORDER = ("latexmk", "pdflatex", "xelatex", "lualatex", "tectonic")
_PAGE_RE = re.compile(r"Output written on .*?\((\d+)\s+page")
_OVERFULL_RE = re.compile(r"Overfull \\hbox.*")
_LATEX_ERR_RE = re.compile(r"^! .*", re.MULTILINE)


def detect_engine(preferred: str = "auto") -> Optional[str]:
    """Return the first available LaTeX compiler executable."""
    if preferred != "auto":
        return preferred if shutil.which(preferred) else None
    for eng in ENGINE_ORDER:
        if shutil.which(eng):
            return eng
    return None


def _run_compiler(engine: str, tex_path: Path) -> Tuple[int, str]:
    workdir = tex_path.parent
    fname = tex_path.name

    if engine == "latexmk":
        cmd = ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", fname]
        proc = subprocess.run(cmd, cwd=workdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return proc.returncode, proc.stdout

    if engine in ("pdflatex", "xelatex", "lualatex"):
        cmd = [engine, "-interaction=nonstopmode", "-halt-on-error", fname]
        combined = []
        rc = 0
        for _ in range(2):
            proc = subprocess.run(cmd, cwd=workdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            combined.append(proc.stdout)
            rc = proc.returncode
            if rc != 0:
                break
        return rc, "\n".join(combined)

    if engine == "tectonic":
        cmd = ["tectonic", "-X", "compile", "--keep-logs", fname]
        proc = subprocess.run(cmd, cwd=workdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return proc.returncode, proc.stdout

    raise ValueError(f"Unsupported engine: {engine}")


def _extract_pdf_pages_with_pdfinfo(pdf_path: Path) -> Optional[int]:
    if not shutil.which("pdfinfo"):
        return None
    proc = subprocess.run(
        ["pdfinfo", str(pdf_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode != 0:
        return None
    match = re.search(r"^Pages:\s+(\d+)", proc.stdout, re.MULTILINE)
    return int(match.group(1)) if match else None


def _check_ats_text_layer(pdf_path: Path) -> Dict[str, object]:
    if not shutil.which("pdftotext"):
        return {"checked": False, "reason": "pdftotext not installed"}
    proc = subprocess.run(
        ["pdftotext", str(pdf_path), "-"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode != 0:
        return {"checked": True, "ok": False, "reason": proc.stderr.strip()}
    text = proc.stdout
    has_email = "@" in text
    has_headings = any(
        h.lower() in text.lower()
        for h in ("experience", "education", "skills", "summary")
    )
    ok = bool(text.strip()) and has_email and has_headings
    return {
        "checked": True,
        "ok": ok,
        "char_count": len(text.strip()),
        "has_email": has_email,
        "has_headings": has_headings,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Compile a .tex CV to PDF and verify layout.")
    parser.add_argument("tex", help="Path to the .tex file to compile.")
    parser.add_argument(
        "--engine",
        default="auto",
        choices=("auto",) + ENGINE_ORDER,
        help="LaTeX compiler engine (default: auto).",
    )
    parser.add_argument("--max-pages", type=int, help="Fail if compiled PDF exceeds this page count.")
    args = parser.parse_args(argv)

    tex_path = Path(args.tex).resolve()
    if not tex_path.is_file():
        print(json.dumps({"status": "error", "error": f"TeX file not found: {tex_path}"}, indent=2))
        return 1

    engine = detect_engine(args.engine)
    if not engine:
        print(
            json.dumps(
                {
                    "status": "compiler_unavailable",
                    "tex_path": str(tex_path),
                    "guidance": (
                        "No LaTeX compiler found (checked latexmk, pdflatex, xelatex, lualatex, tectonic). "
                        "Install Tectonic (`brew install tectonic` or "
                        "`curl --proto '=https' --tlsv1.2 -fsSL https://drop-sh.fullyjustified.net | sh`) "
                        "or TeX Live, or upload the .tex file to Overleaf."
                    ),
                },
                indent=2,
            )
        )
        return 2

    rc, stdout_log = _run_compiler(engine, tex_path)
    log_path = tex_path.with_suffix(".log")
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    combined_log = f"{stdout_log}\n{log_text}"

    pdf_path = tex_path.with_suffix(".pdf")
    page_match = _PAGE_RE.search(combined_log)
    pages = int(page_match.group(1)) if page_match else None
    if pages is None and pdf_path.is_file():
        pages = _extract_pdf_pages_with_pdfinfo(pdf_path)

    overfull = _OVERFULL_RE.findall(combined_log)
    latex_errors = _LATEX_ERR_RE.findall(combined_log)
    ats_layer = _check_ats_text_layer(pdf_path) if pdf_path.is_file() else {"checked": False}

    page_limit_ok = True
    if args.max_pages is not None:
        page_limit_ok = pages is not None and pages <= args.max_pages

    ok = rc == 0 and pdf_path.is_file() and page_limit_ok and (ats_layer.get("ok", True))

    result = {
        "status": "ok" if ok else "failed",
        "engine": engine,
        "tex_path": str(tex_path),
        "pdf_path": str(pdf_path) if pdf_path.is_file() else None,
        "pages": pages,
        "max_pages": args.max_pages,
        "overfull_hbox_count": len(overfull),
        "overfull_hbox_samples": overfull[:5],
        "latex_errors": latex_errors[:5],
        "ats_text_layer": ats_layer,
    }
    print(json.dumps(result, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
