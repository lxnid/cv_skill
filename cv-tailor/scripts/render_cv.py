#!/usr/bin/env python3
"""Render a YAML CV selection against the career library and locked LaTeX template."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cvlib  # noqa: E402

TEMPLATE_PATH = cvlib.SKILL_DIR / "assets" / "template" / "cv-template.tex"
DEFAULT_SECTIONS = [
    "summary",
    "experience",
    "projects",
    "skills",
    "education",
    "achievements",
    "referees",
]


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "tailored"


def _short_display_url(url: str) -> str:
    stripped = re.sub(r"^https?://(?:www\.)?", "", url).rstrip("/")
    return stripped


def _index_by_id(items: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {item["id"]: item for item in items}


def _resolve_bullets(
    selected_bullets: List[Any],
    available_bullets: List[Dict[str, Any]],
    owner_label: str,
) -> List[str]:
    bullet_map = _index_by_id(available_bullets)
    resolved: List[str] = []
    for entry in selected_bullets:
        if isinstance(entry, str):
            if entry not in bullet_map:
                raise ValueError(f"{owner_label}: unknown bullet id '{entry}'")
            resolved.append(bullet_map[entry]["text"])
        elif isinstance(entry, dict):
            src_id = entry.get("from")
            new_text = entry.get("text")
            if not src_id or src_id not in bullet_map:
                raise ValueError(f"{owner_label}: rewritten bullet has invalid 'from' id '{src_id}'")
            if not isinstance(new_text, str) or not new_text.strip():
                raise ValueError(f"{owner_label}: rewritten bullet from '{src_id}' missing 'text'")
            resolved.append(new_text.strip())
        else:
            raise ValueError(f"{owner_label}: invalid bullet selector {entry!r}")
    return resolved


def render_cv_tex(
    lib: Dict[str, Any],
    selection: Dict[str, Any],
    template_text: Optional[str] = None,
) -> str:
    """Validate selection against library and render complete LaTeX source."""
    lib_errors = cvlib.validate_library(lib)
    if lib_errors:
        raise ValueError("Invalid career library:\n- " + "\n- ".join(lib_errors))

    template = template_text if template_text is not None else TEMPLATE_PATH.read_text(encoding="utf-8")
    profile = lib["profile"]
    meta = selection.get("meta") or {}

    paper = str(profile.get("paper", "a4")).lower()
    paper_opt = "letterpaper" if paper == "letter" else "a4paper"

    name = profile["name"]
    headline = selection.get("headline") or profile.get("headline", "")

    primary_parts: List[str] = []
    if profile.get("location"):
        primary_parts.append(cvlib.latex_escape(profile["location"]))
    if profile.get("email"):
        email_raw = profile["email"].strip()
        email_esc = cvlib.latex_escape(email_raw)
        primary_parts.append(f"\\href{{mailto:{cvlib.latex_escape_url(email_raw)}}}{{{email_esc}}}")
    if profile.get("phone"):
        primary_parts.append(cvlib.latex_escape(profile["phone"]))

    link_parts: List[str] = []
    for link in profile.get("links") or []:
        url = str(link.get("url", "")).strip()
        if url:
            disp = cvlib.latex_escape(_short_display_url(url))
            link_parts.append(f"\\href{{{cvlib.latex_escape_url(url)}}}{{{disp}}}")

    contact_lines = [line for line in (" | ".join(primary_parts), " | ".join(link_parts)) if line]
    contact_line = "\\\\ ".join(contact_lines)
    body_lines: List[str] = [
        f"\\cvHeader{{{cvlib.latex_escape(name)}}}{{{cvlib.latex_escape(headline)}}}{{{contact_line}}}"
    ]

    sections = selection.get("sections") or DEFAULT_SECTIONS
    summaries_by_id = _index_by_id(profile.get("summaries", []))
    exp_by_id = _index_by_id(lib["experience"])
    proj_by_id = _index_by_id(lib["projects"])
    edu_by_id = _index_by_id(lib["education"])
    ach_by_id = _index_by_id(lib["achievements"])
    ref_by_id = _index_by_id(lib["referees"])
    skill_lookup = cvlib.build_skill_lookup(lib["skills"])

    for section in sections:
        if section == "summary" and selection.get("summary"):
            sum_sel = selection["summary"]
            if isinstance(sum_sel, dict) and "id" in sum_sel:
                sid = sum_sel["id"]
                if sid not in summaries_by_id:
                    raise ValueError(f"Unknown summary id '{sid}'")
                sum_text = summaries_by_id[sid]["text"]
            elif isinstance(sum_sel, dict) and "text" in sum_sel:
                based_on = sum_sel.get("based_on")
                if not based_on or based_on not in summaries_by_id:
                    raise ValueError(f"Custom summary must reference valid 'based_on' id (got {based_on!r})")
                sum_text = str(sum_sel["text"]).strip()
            else:
                raise ValueError(f"Invalid summary selector: {sum_sel!r}")
            body_lines.append("\\cvSection{Summary}")
            body_lines.append(f"{{\\small {cvlib.latex_escape(sum_text)}\\par}}")

        elif section == "experience" and selection.get("experience"):
            body_lines.append("\\cvSection{Experience}")
            for role_sel in selection["experience"]:
                rid = role_sel.get("id")
                if rid not in exp_by_id:
                    raise ValueError(f"Unknown experience id '{rid}'")
                role = exp_by_id[rid]
                dates = cvlib.format_date_range(role["start"], role["end"])
                body_lines.append(
                    f"\\cvEntry{{{cvlib.latex_escape(role['title'])}}}"
                    f"{{{cvlib.latex_escape(dates)}}}"
                    f"{{{cvlib.latex_escape(role['company'])}}}"
                    f"{{{cvlib.latex_escape(role['location'])}}}"
                )
                bullets = _resolve_bullets(role_sel.get("bullets") or [], role["bullets"], f"experience[{rid}]")
                if bullets:
                    body_lines.append("\\begin{cvBullets}")
                    for b in bullets:
                        body_lines.append(f"  \\cvBullet{{{cvlib.latex_escape(b)}}}")
                    body_lines.append("\\end{cvBullets}")

        elif section == "projects" and selection.get("projects"):
            body_lines.append("\\cvSection{Projects}")
            for proj_sel in selection["projects"]:
                pid = proj_sel.get("id")
                if pid not in proj_by_id:
                    raise ValueError(f"Unknown project id '{pid}'")
                proj = proj_by_id[pid]
                tech_list = ", ".join(proj.get("tech") or [])
                meta_parts: List[str] = []
                if tech_list:
                    meta_parts.append(cvlib.latex_escape(tech_list))
                if proj.get("url"):
                    url = str(proj["url"]).strip()
                    meta_parts.append(
                        f"\\href{{{cvlib.latex_escape_url(url)}}}{{{cvlib.latex_escape(_short_display_url(url))}}}"
                    )
                meta_str = " | ".join(meta_parts)

                date_str = ""
                if proj.get("start") and proj.get("end"):
                    date_str = cvlib.format_date_range(proj["start"], proj["end"])
                elif proj.get("start"):
                    date_str = cvlib.format_date(proj["start"])

                body_lines.append(
                    f"\\cvProject{{{cvlib.latex_escape(proj['name'])}}}"
                    f"{{{meta_str}}}"
                    f"{{{cvlib.latex_escape(date_str)}}}"
                )
                bullets = _resolve_bullets(proj_sel.get("bullets") or [], proj["bullets"], f"projects[{pid}]")
                if bullets:
                    body_lines.append("\\begin{cvBullets}")
                    for b in bullets:
                        body_lines.append(f"  \\cvBullet{{{cvlib.latex_escape(b)}}}")
                    body_lines.append("\\end{cvBullets}")

        elif section == "skills" and selection.get("skills"):
            unknown_skills: List[str] = []
            skill_rows: List[str] = []
            for grp in selection["skills"]:
                gname = grp.get("group", "")
                items = grp.get("items") or []
                verified_items: List[str] = []
                for skill in items:
                    if str(skill).strip().lower() not in skill_lookup:
                        unknown_skills.append(str(skill))
                    else:
                        verified_items.append(str(skill).strip())
                if verified_items:
                    skill_rows.append(
                        f"\\cvSkillRow{{{cvlib.latex_escape(gname)}}}{{{cvlib.latex_escape(', '.join(verified_items))}}}"
                    )
            if unknown_skills:
                raise ValueError(
                    "Selection references skills not present in skills.yaml: "
                    + ", ".join(unknown_skills)
                )
            if skill_rows:
                body_lines.append("\\cvSection{Skills}")
                body_lines.extend(skill_rows)

        elif section == "education" and selection.get("education"):
            body_lines.append("\\cvSection{Education}")
            for eid in selection["education"]:
                if eid not in edu_by_id:
                    raise ValueError(f"Unknown education id '{eid}'")
                edu = edu_by_id[eid]
                dates = cvlib.format_date_range(edu["start"], edu["end"])
                body_lines.append(
                    f"\\cvEntry{{{cvlib.latex_escape(edu['degree'])}}}"
                    f"{{{cvlib.latex_escape(dates)}}}"
                    f"{{{cvlib.latex_escape(edu['institution'])}}}"
                    f"{{{cvlib.latex_escape(edu.get('location', ''))}}}"
                )
                details = [str(d).strip() for d in (edu.get("details") or []) if str(d).strip()]
                grade = str(edu.get("grade") or "").strip()
                if grade and details:
                    first_line = f"{grade} | {details[0]}"
                    body_lines.append(f"\\cvSubline{{{cvlib.latex_escape(first_line)}}}")
                    for extra in details[1:]:
                        body_lines.append(f"\\cvSubline{{{cvlib.latex_escape(extra)}}}")
                elif grade:
                    body_lines.append(f"\\cvSubline{{{cvlib.latex_escape(grade)}}}")
                else:
                    for extra in details:
                        body_lines.append(f"\\cvSubline{{{cvlib.latex_escape(extra)}}}")

        elif section == "achievements" and selection.get("achievements"):
            body_lines.append("\\cvSection{Achievements \\& Certifications}")
            body_lines.append("\\begin{cvBullets}")
            for aid in selection["achievements"]:
                if aid not in ach_by_id:
                    raise ValueError(f"Unknown achievement id '{aid}'")
                ach = ach_by_id[aid]
                date_str = cvlib.format_date(ach["date"])
                entry_str = f"**{ach['title']}** -- {ach['issuer']} ({date_str})"
                if ach.get("text"):
                    entry_str += f": {ach['text']}"
                body_lines.append(f"  \\cvBullet{{{cvlib.latex_escape(entry_str)}}}")
            body_lines.append("\\end{cvBullets}")

        elif section == "referees":
            ref_mode = str(meta.get("referees", "on_request")).lower()
            if ref_mode == "omit":
                continue
            body_lines.append("\\cvSection{References}")
            if ref_mode == "on_request":
                body_lines.append("{\\small References available upon request.\\par}")
            elif ref_mode == "include":
                ref_ids = selection.get("referees") or []
                if not ref_ids:
                    raise ValueError("meta.referees is 'include' but no referee IDs were selected")
                body_lines.append("\\begin{cvBullets}")
                for rfid in ref_ids:
                    if rfid not in ref_by_id:
                        raise ValueError(f"Unknown referee id '{rfid}'")
                    ref = ref_by_id[rfid]
                    parts = [f"**{ref['name']}**", ref["title"], ref["organization"], ref["email"]]
                    if ref.get("phone"):
                        parts.append(ref["phone"])
                    if ref.get("relationship"):
                        parts.append(ref["relationship"])
                    body_lines.append(f"  \\cvBullet{{{cvlib.latex_escape(' | '.join(parts))}}}")
                body_lines.append("\\end{cvBullets}")
            else:
                raise ValueError(f"Invalid meta.referees mode '{ref_mode}' (expected on_request|include|omit)")

    pdf_title = f"{name} - CV"
    if meta.get("target_role"):
        pdf_title = f"{name} - {meta['target_role']}"

    rendered = template

    paper_re = re.compile(r"^.*% CV:PAPER\s*$", re.MULTILINE)
    if not paper_re.search(rendered):
        raise ValueError("Template missing CV:PAPER marker")
    rendered = paper_re.sub(
        lambda m: re.sub(r"\b(?:a4paper|letterpaper)\b", lambda _: paper_opt, m.group(0)),
        rendered,
        count=1,
    )

    meta_re = re.compile(r"^.*% CV:PDFMETA\s*$", re.MULTILINE)
    if not meta_re.search(rendered):
        raise ValueError("Template missing CV:PDFMETA marker")
    meta_line = (
        f"\\hypersetup{{pdftitle={{{cvlib.latex_escape(pdf_title)}}},"
        f"pdfauthor={{{cvlib.latex_escape(name)}}}}} % CV:PDFMETA"
    )
    rendered = meta_re.sub(lambda _: meta_line, rendered, count=1)

    body_re = re.compile(r"(% === CV:BODY:BEGIN ===\n)(.*?)(\n% === CV:BODY:END ===)", re.DOTALL)
    if not body_re.search(rendered):
        raise ValueError("Template missing CV:BODY:BEGIN/END markers")
    body_text = "\n".join(body_lines)
    rendered = body_re.sub(lambda m: m.group(1) + body_text + m.group(3), rendered, count=1)

    return rendered


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Render a selection YAML into a LaTeX CV.")
    parser.add_argument("--selection", help="Path to selection YAML (defaults to <data_dir>/selections/default.yaml).")
    parser.add_argument("--out", help="Output .tex file path (defaults to build/<slug>/cv.tex).")
    parser.add_argument("--data-dir", help="Explicit career library directory.")
    args = parser.parse_args(argv)

    data_dir, source = cvlib.resolve_data_dir(args.data_dir)
    lib = cvlib.load_library(data_dir)

    selection_path = Path(args.selection).resolve() if args.selection else (data_dir / "selections" / "default.yaml")
    selection = cvlib.load_yaml_file(selection_path)

    tex_source = render_cv_tex(lib, selection)

    if args.out:
        out_path = Path(args.out)
    else:
        meta = selection.get("meta") or {}
        slug_src = f"{meta.get('company', '')}-{meta.get('target_role', '')}".strip("-")
        slug = _slugify(slug_src) if slug_src else "default"
        out_path = Path("build") / slug / "cv.tex"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(tex_source, encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "ok",
                "tex_path": str(out_path),
                "selection": str(selection_path),
                "data_source": source,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
