#!/usr/bin/env python3
"""Shared library resolution, YAML loading, validation, and LaTeX escaping for cv-tailor."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml
except ImportError:
    print(
        "ERROR: PyYAML is required. Install it with:\n"
        "  python3 -m pip install pyyaml",
        file=sys.stderr,
    )
    sys.exit(1)

SKILL_DIR = Path(__file__).resolve().parent.parent
REQUIRED_LIBRARY_FILES = (
    "profile.yaml",
    "experience.yaml",
    "projects.yaml",
    "education.yaml",
    "skills.yaml",
    "achievements.yaml",
    "referees.yaml",
)

_MONTH_NAMES = {
    "01": "Jan",
    "02": "Feb",
    "03": "Mar",
    "04": "Apr",
    "05": "May",
    "06": "Jun",
    "07": "Jul",
    "08": "Aug",
    "09": "Sep",
    "10": "Oct",
    "11": "Nov",
    "12": "Dec",
}

_DATE_RE = re.compile(r"^\d{4}(?:-(?:0[1-9]|1[0-2]))?$")

_LATEX_ESCAPE_MAP = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_LATEX_ESCAPE_RE = re.compile(r"[\\{}&%$#_~^]")
_BOLD_SPLIT_RE = re.compile(r"(\*\*[^*]+\*\*)")


def find_dotenv(start_dir: Optional[Path] = None) -> Optional[Path]:
    """Walk up from skill/script directory to locate a repo-root .env file."""
    current = (start_dir or SKILL_DIR).resolve()
    for candidate_dir in (current, current.parent, current.parent.parent):
        env_path = candidate_dir / ".env"
        if env_path.is_file():
            return env_path
    return None


def parse_dotenv(env_path: Path) -> Dict[str, str]:
    """Parse KEY=VALUE pairs from a .env file without external dependencies."""
    values: Dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if key:
            values[key] = val
    return values


def resolve_data_dir(
    explicit_dir: Optional[str] = None,
    skill_dir: Optional[Path] = None,
) -> Tuple[Path, str]:
    """Resolve active career library directory.

    Priority:
      1. Explicit CLI override (`--data-dir`)
      2. `CV_DATA_DIR` environment variable or repo-root `.env`
      3. `<skill_dir>/data/private/` if `profile.yaml` exists there
      4. `<skill_dir>/data/sample/`
    """
    base_skill = (skill_dir or SKILL_DIR).resolve()

    if explicit_dir:
        return Path(explicit_dir).expanduser().resolve(), "explicit"

    env_val = os.environ.get("CV_DATA_DIR", "").strip()
    if not env_val:
        dotenv_path = find_dotenv(base_skill)
        if dotenv_path is not None:
            env_val = parse_dotenv(dotenv_path).get("CV_DATA_DIR", "").strip()

    if env_val:
        resolved = Path(env_val).expanduser()
        if not resolved.is_absolute():
            dotenv_path = find_dotenv(base_skill)
            anchor = dotenv_path.parent if dotenv_path else base_skill
            resolved = (anchor / resolved).resolve()
        else:
            resolved = resolved.resolve()
        return resolved, "env"

    private_dir = base_skill / "data" / "private"
    if (private_dir / "profile.yaml").is_file():
        return private_dir, "private"

    return base_skill / "data" / "sample", "sample"


def load_yaml_file(path: Path) -> Any:
    """Read and parse a single YAML file."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing required YAML file: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_library(data_dir: Path) -> Dict[str, Any]:
    """Load all career library YAML files from data_dir."""
    data_dir = Path(data_dir)
    return {
        "profile": load_yaml_file(data_dir / "profile.yaml"),
        "experience": load_yaml_file(data_dir / "experience.yaml"),
        "projects": load_yaml_file(data_dir / "projects.yaml"),
        "education": load_yaml_file(data_dir / "education.yaml"),
        "skills": load_yaml_file(data_dir / "skills.yaml"),
        "achievements": load_yaml_file(data_dir / "achievements.yaml"),
        "referees": load_yaml_file(data_dir / "referees.yaml"),
    }


def _is_valid_date(value: Any, allow_present: bool = False) -> bool:
    if not isinstance(value, str):
        return False
    stripped = value.strip()
    if allow_present and stripped.lower() == "present":
        return True
    return bool(_DATE_RE.match(stripped))


def _check_unique_ids(items: List[Dict[str, Any]], label: str, errors: List[str]) -> None:
    seen: set = set()
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"{label}[{idx}] must be a mapping")
            continue
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            errors.append(f"{label}[{idx}] is missing a non-empty 'id'")
            continue
        if item_id in seen:
            errors.append(f"{label}: duplicate id '{item_id}'")
        seen.add(item_id)


def _validate_bullets(bullets: Any, parent_label: str, errors: List[str]) -> None:
    if not isinstance(bullets, list) or not bullets:
        errors.append(f"{parent_label}: 'bullets' must be a non-empty list")
        return
    seen: set = set()
    for idx, bullet in enumerate(bullets):
        if not isinstance(bullet, dict):
            errors.append(f"{parent_label}.bullets[{idx}] must be a mapping")
            continue
        bid = bullet.get("id")
        if not isinstance(bid, str) or not bid.strip():
            errors.append(f"{parent_label}.bullets[{idx}] missing 'id'")
        elif bid in seen:
            errors.append(f"{parent_label}: duplicate bullet id '{bid}'")
        else:
            seen.add(bid)
        if not isinstance(bullet.get("text"), str) or not bullet["text"].strip():
            errors.append(f"{parent_label}.bullets[{idx}] missing non-empty 'text'")


def validate_library(lib: Dict[str, Any]) -> List[str]:
    """Validate structure, required fields, dates, and ID uniqueness across the library."""
    errors: List[str] = []

    profile = lib.get("profile")
    if not isinstance(profile, dict):
        errors.append("profile.yaml must be a mapping")
    else:
        for req in ("name", "email"):
            if not isinstance(profile.get(req), str) or not profile[req].strip():
                errors.append(f"profile.yaml: missing required field '{req}'")
        paper = profile.get("paper", "a4")
        if paper not in ("a4", "letter"):
            errors.append(f"profile.yaml: 'paper' must be 'a4' or 'letter' (got {paper!r})")
        summaries = profile.get("summaries")
        if not isinstance(summaries, list) or not summaries:
            errors.append("profile.yaml: 'summaries' must be a non-empty list")
        else:
            _check_unique_ids(summaries, "profile.summaries", errors)
            for idx, s in enumerate(summaries):
                if isinstance(s, dict) and (not isinstance(s.get("text"), str) or not s["text"].strip()):
                    errors.append(f"profile.summaries[{idx}] missing non-empty 'text'")

    experience = lib.get("experience")
    if not isinstance(experience, list):
        errors.append("experience.yaml must be a list")
    else:
        _check_unique_ids(experience, "experience", errors)
        for idx, role in enumerate(experience):
            if not isinstance(role, dict):
                continue
            rid = role.get("id", f"index {idx}")
            for req in ("title", "company", "location", "start", "end"):
                if not isinstance(role.get(req), str) or not role[req].strip():
                    errors.append(f"experience[{rid}]: missing '{req}'")
            if role.get("start") and not _is_valid_date(role["start"], allow_present=False):
                errors.append(f"experience[{rid}]: invalid start date '{role['start']}' (expected YYYY-MM)")
            if role.get("end") and not _is_valid_date(role["end"], allow_present=True):
                errors.append(f"experience[{rid}]: invalid end date '{role['end']}' (expected YYYY-MM or 'present')")
            _validate_bullets(role.get("bullets"), f"experience[{rid}]", errors)

    projects = lib.get("projects")
    if not isinstance(projects, list):
        errors.append("projects.yaml must be a list")
    else:
        _check_unique_ids(projects, "projects", errors)
        for idx, proj in enumerate(projects):
            if not isinstance(proj, dict):
                continue
            pid = proj.get("id", f"index {idx}")
            if not isinstance(proj.get("name"), str) or not proj["name"].strip():
                errors.append(f"projects[{pid}]: missing 'name'")
            if proj.get("start") and not _is_valid_date(proj["start"], allow_present=False):
                errors.append(f"projects[{pid}]: invalid start date '{proj['start']}'")
            if proj.get("end") and not _is_valid_date(proj["end"], allow_present=True):
                errors.append(f"projects[{pid}]: invalid end date '{proj['end']}'")
            _validate_bullets(proj.get("bullets"), f"projects[{pid}]", errors)

    education = lib.get("education")
    if not isinstance(education, list):
        errors.append("education.yaml must be a list")
    else:
        _check_unique_ids(education, "education", errors)
        for idx, edu in enumerate(education):
            if not isinstance(edu, dict):
                continue
            eid = edu.get("id", f"index {idx}")
            for req in ("degree", "institution", "start", "end"):
                if not isinstance(edu.get(req), str) or not edu[req].strip():
                    errors.append(f"education[{eid}]: missing '{req}'")
            if edu.get("start") and not _is_valid_date(edu["start"], allow_present=False):
                errors.append(f"education[{eid}]: invalid start date '{edu['start']}'")
            if edu.get("end") and not _is_valid_date(edu["end"], allow_present=True):
                errors.append(f"education[{eid}]: invalid end date '{edu['end']}'")

    skills = lib.get("skills")
    if not isinstance(skills, dict) or not isinstance(skills.get("groups"), list):
        errors.append("skills.yaml must be a mapping with a 'groups' list")
    else:
        groups = skills["groups"]
        _check_unique_ids(groups, "skills.groups", errors)
        for idx, grp in enumerate(groups):
            if not isinstance(grp, dict):
                continue
            gid = grp.get("id", f"index {idx}")
            if not isinstance(grp.get("name"), str) or not grp["name"].strip():
                errors.append(f"skills.groups[{gid}]: missing 'name'")
            items = grp.get("items")
            if not isinstance(items, list) or not items:
                errors.append(f"skills.groups[{gid}]: 'items' must be a non-empty list")
            else:
                for i_idx, item in enumerate(items):
                    if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
                        errors.append(f"skills.groups[{gid}].items[{i_idx}] missing 'name'")

    achievements = lib.get("achievements")
    if not isinstance(achievements, list):
        errors.append("achievements.yaml must be a list")
    else:
        _check_unique_ids(achievements, "achievements", errors)
        allowed_types = {"award", "certification", "publication", "other"}
        for idx, ach in enumerate(achievements):
            if not isinstance(ach, dict):
                continue
            aid = ach.get("id", f"index {idx}")
            if ach.get("type") not in allowed_types:
                errors.append(f"achievements[{aid}]: 'type' must be one of {sorted(allowed_types)}")
            for req in ("title", "issuer", "date"):
                if not isinstance(ach.get(req), str) or not ach[req].strip():
                    errors.append(f"achievements[{aid}]: missing '{req}'")
            if ach.get("date") and not _is_valid_date(ach["date"], allow_present=False):
                errors.append(f"achievements[{aid}]: invalid date '{ach['date']}'")

    referees = lib.get("referees")
    if not isinstance(referees, list):
        errors.append("referees.yaml must be a list")
    else:
        _check_unique_ids(referees, "referees", errors)
        for idx, ref in enumerate(referees):
            if not isinstance(ref, dict):
                continue
            rfid = ref.get("id", f"index {idx}")
            for req in ("name", "title", "organization", "email"):
                if not isinstance(ref.get(req), str) or not ref[req].strip():
                    errors.append(f"referees[{rfid}]: missing '{req}'")

    return errors


def _escape_plain(text: str) -> str:
    normalized = text.replace("\u2013", "--").replace("\u2014", "---")
    return _LATEX_ESCAPE_RE.sub(lambda m: _LATEX_ESCAPE_MAP[m.group(0)], normalized)


def latex_escape(text: str) -> str:
    """Escape LaTeX special characters in plain text while preserving **bold** markup."""
    if not text:
        return ""
    parts = _BOLD_SPLIT_RE.split(str(text))
    rendered: List[str] = []
    for part in parts:
        if len(part) > 4 and part.startswith("**") and part.endswith("**"):
            inner = _escape_plain(part[2:-2])
            rendered.append(f"\\textbf{{{inner}}}")
        else:
            rendered.append(_escape_plain(part))
    return "".join(rendered)


def latex_escape_url(url: str) -> str:
    """Prepare a URL for use inside \\href{url}{...}."""
    return url.replace("%", r"\%").replace("#", r"\#").replace("&", r"\&")


def format_date(value: str) -> str:
    """Format 'YYYY-MM' -> 'MMM YYYY' or 'present' -> 'Present'."""
    s = str(value).strip()
    if s.lower() == "present":
        return "Present"
    if "-" in s:
        year, month = s.split("-", 1)
        return f"{_MONTH_NAMES.get(month, month)} {year}"
    return s


def format_date_range(start: str, end: str) -> str:
    """Format a start/end date pair with a LaTeX en-dash, collapsing identical dates."""
    s_fmt = format_date(start)
    e_fmt = format_date(end)
    if s_fmt == e_fmt:
        return s_fmt
    return f"{s_fmt} -- {e_fmt}"


def build_skill_lookup(skills_data: Dict[str, Any]) -> Dict[str, str]:
    """Return case-insensitive lookup mapping skill name/alias -> canonical skill name."""
    lookup: Dict[str, str] = {}
    for group in skills_data.get("groups", []):
        for item in group.get("items", []):
            canonical = item["name"].strip()
            lookup[canonical.lower()] = canonical
            for alias in item.get("aliases") or []:
                lookup[str(alias).strip().lower()] = canonical
    return lookup


def library_counts(lib: Dict[str, Any]) -> Dict[str, int]:
    """Count records in each section of the loaded library."""
    skill_count = sum(len(g.get("items", [])) for g in lib["skills"].get("groups", []))
    return {
        "summaries": len(lib["profile"].get("summaries", [])),
        "experience": len(lib["experience"]),
        "projects": len(lib["projects"]),
        "skills": skill_count,
        "education": len(lib["education"]),
        "achievements": len(lib["achievements"]),
        "referees": len(lib["referees"]),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect and validate cv-tailor career library.")
    parser.add_argument("--data-dir", help="Explicit path to career library directory.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("info", help="Print active data directory, source, and item counts.")
    sub.add_parser("validate", help="Validate all YAML library files.")

    args = parser.parse_args(argv)
    data_dir, source = resolve_data_dir(args.data_dir)

    if args.command == "info":
        if not data_dir.is_dir():
            print(json.dumps({"error": f"Data directory does not exist: {data_dir}", "source": source}, indent=2))
            return 1
        lib = load_library(data_dir)
        payload = {
            "data_dir": str(data_dir),
            "source": source,
            "candidate": lib["profile"].get("name", ""),
            "counts": library_counts(lib),
        }
        if source == "sample":
            payload["warning"] = (
                "Using fictional SAMPLE data (Alex Morgan). Provide your own YAML library in "
                "cv-tailor/data/private/ or set CV_DATA_DIR."
            )
            print(
                "WARNING: Active CV library is the fictional SAMPLE dataset (Alex Morgan).",
                file=sys.stderr,
            )
        print(json.dumps(payload, indent=2))
        return 0

    if args.command == "validate":
        if not data_dir.is_dir():
            print(json.dumps({"valid": False, "errors": [f"Missing data directory: {data_dir}"]}, indent=2))
            return 1
        lib = load_library(data_dir)
        errors = validate_library(lib)
        print(
            json.dumps(
                {
                    "valid": len(errors) == 0,
                    "data_dir": str(data_dir),
                    "source": source,
                    "errors": errors,
                },
                indent=2,
            )
        )
        return 0 if not errors else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
