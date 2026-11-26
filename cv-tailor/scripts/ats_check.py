#!/usr/bin/env python3
"""Evaluate ATS keyword coverage and LaTeX structural compliance."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cvlib  # noqa: E402
import render_cv  # noqa: E402

# Curated technical and engineering keywords for reliable JD extraction.
KNOWN_KEYWORDS = (
    "C++",
    "C#",
    ".NET",
    "Node.js",
    "Next.js",
    "React",
    "TypeScript",
    "JavaScript",
    "Python",
    "Go",
    "Rust",
    "Java",
    "Kotlin",
    "SQL",
    "PL/pgSQL",
    "PostgreSQL",
    "MySQL",
    "SQLite",
    "ClickHouse",
    "Redis",
    "MongoDB",
    "Kafka",
    "Apache Kafka",
    "RabbitMQ",
    "gRPC",
    "GraphQL",
    "REST",
    "REST APIs",
    "OpenAPI",
    "FastAPI",
    "Django",
    "Flask",
    "Microservices",
    "Distributed Systems",
    "Kubernetes",
    "Docker",
    "Terraform",
    "AWS",
    "GCP",
    "Azure",
    "EKS",
    "RDS",
    "S3",
    "CI/CD",
    "GitHub Actions",
    "GitLab CI",
    "Helm",
    "Linux",
    "OpenTelemetry",
    "Prometheus",
    "Grafana",
    "Pytest",
    "Cypress",
    "Git",
    "Observability",
    "SLO",
    "MTTR",
    "Latency",
    "Availability",
    "Bash",
    "CKA",
)

FORBIDDEN_BODY_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"\\begin\{tabularx?\}", "Avoid tabular/tabularx layout grids in CV body."),
    (r"\\begin\{multicols?\}", "Avoid multi-column layouts in CV body."),
    (r"\\includegraphics", "Avoid embedded images/photos in ATS CV body."),
    (r"fontawesome|\\fa[A-Z]", "Avoid icon fonts (fontawesome) that break ATS extraction."),
    (r"\\vspace", "Avoid manual \\vspace layout overrides inside document body."),
    (r"\\scalebox|\\resizebox", "Avoid scaling boxes inside document body."),
    (r"\\linespread", "Avoid linespread overrides inside document body."),
)

STANDARD_HEADINGS = ("summary", "experience", "skills", "education")


def _boundary_pattern(term: str) -> re.Pattern:
    escaped = re.escape(term)
    return re.compile(
        rf"(?<![A-Za-z0-9_+#-])(?<![A-Za-z0-9]\.){escaped}(?![A-Za-z0-9_+#-]|\.[A-Za-z0-9])",
        re.IGNORECASE,
    )


def extract_jd_keywords(jd_text: str) -> List[str]:
    """Extract canonical ATS keywords from a job description."""
    found: List[str] = []
    seen_lower: Set[str] = set()
    for kw in KNOWN_KEYWORDS:
        if _boundary_pattern(kw).search(jd_text):
            low = kw.lower()
            if low not in seen_lower:
                seen_lower.add(low)
                found.append(kw)
    return found


def strip_latex_to_text(tex_source: str) -> str:
    """Convert rendered LaTeX body to plain searchable text."""
    body_match = re.search(r"\\begin\{document\}(.*?)\\end\{document\}", tex_source, re.DOTALL)
    text = body_match.group(1) if body_match else tex_source
    text = re.sub(r"\\href\{[^}]*\}\{([^}]*)\}", r"\1", text)
    text = re.sub(r"\\[a-zA-Z]+\*?", " ", text)
    text = text.replace("{", " ").replace("}", " ").replace("\\&", "&").replace("\\%", "%")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def lint_tex(tex_source: str) -> List[str]:
    """Check rendered LaTeX body for ATS-unfriendly constructs and missing essentials."""
    issues: List[str] = []
    body_match = re.search(r"\\begin\{document\}(.*?)\\end\{document\}", tex_source, re.DOTALL)
    body = body_match.group(1) if body_match else tex_source

    for pattern, message in FORBIDDEN_BODY_PATTERNS:
        if re.search(pattern, body):
            issues.append(message)

    plain = strip_latex_to_text(tex_source)
    plain_lower = plain.lower()
    for heading in STANDARD_HEADINGS:
        if heading not in plain_lower:
            issues.append(f"Missing standard ATS section heading: '{heading.title()}'.")

    if not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", plain):
        issues.append("No email address found in document body.")

    return issues


def score_keywords(jd_keywords: List[str], cv_text: str) -> Dict[str, object]:
    """Compute matched/missing keywords and coverage percentage."""
    matched: List[str] = []
    missing: List[str] = []
    for kw in jd_keywords:
        if _boundary_pattern(kw).search(cv_text):
            matched.append(kw)
        else:
            missing.append(kw)
    total = len(jd_keywords)
    coverage = round((len(matched) / total) * 100.0, 1) if total else 100.0
    return {
        "total_keywords": total,
        "matched_count": len(matched),
        "coverage_pct": coverage,
        "matched_keywords": matched,
        "missing_keywords": missing,
    }


def _load_text_from_selection(selection_path: Path, data_dir: Path) -> Tuple[str, str]:
    lib = cvlib.load_library(data_dir)
    selection = cvlib.load_yaml_file(selection_path)
    tex_source = render_cv.render_cv_tex(lib, selection)
    return strip_latex_to_text(tex_source), tex_source


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze ATS keyword fit and LaTeX compliance.")
    parser.add_argument("--jd", required=True, help="Path to Job Description text file.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tex", help="Path to rendered .tex CV file.")
    group.add_argument("--pdf", help="Path to compiled .pdf CV file (requires pdftotext).")
    group.add_argument("--selection", help="Path to selection YAML file.")
    parser.add_argument("--base", help="Optional baseline selection YAML to compute keyword delta.")
    parser.add_argument("--data-dir", help="Explicit career library directory.")
    args = parser.parse_args(argv)

    jd_text = Path(args.jd).read_text(encoding="utf-8")
    jd_keywords = extract_jd_keywords(jd_text)

    data_dir, _ = cvlib.resolve_data_dir(args.data_dir)
    tex_source: Optional[str] = None

    if args.tex:
        tex_source = Path(args.tex).read_text(encoding="utf-8")
        cv_text = strip_latex_to_text(tex_source)
    elif args.selection:
        cv_text, tex_source = _load_text_from_selection(Path(args.selection), data_dir)
    else:
        if not shutil.which("pdftotext"):
            print("ERROR: pdftotext is required to inspect --pdf input.", file=sys.stderr)
            return 1
        proc = subprocess.run(
            ["pdftotext", args.pdf, "-"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if proc.returncode != 0:
            print(f"ERROR: pdftotext failed: {proc.stderr}", file=sys.stderr)
            return 1
        cv_text = proc.stdout

    report: Dict[str, object] = score_keywords(jd_keywords, cv_text)

    if args.base:
        base_text, _ = _load_text_from_selection(Path(args.base), data_dir)
        base_score = score_keywords(jd_keywords, base_text)
        report["base_coverage_pct"] = base_score["coverage_pct"]
        report["delta_pct"] = round(float(report["coverage_pct"]) - float(base_score["coverage_pct"]), 1)

    lint_issues = lint_tex(tex_source) if tex_source is not None else []
    report["lint_issues"] = lint_issues
    report["ats_pass"] = len(lint_issues) == 0

    print(json.dumps(report, indent=2))
    return 0 if not lint_issues else 1


if __name__ == "__main__":
    sys.exit(main())
