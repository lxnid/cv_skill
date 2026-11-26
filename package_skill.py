#!/usr/bin/env python3
"""Package the cv-tailor skill into a distributable ZIP archive."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent
SKILL_DIR = REPO_ROOT / "cv-tailor"
DEFAULT_OUT_DIR = REPO_ROOT / "dist"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import cvlib  # noqa: E402


def validate_skill_frontmatter(skill_md: Path) -> None:
    """Validate SKILL.md YAML frontmatter has name and description <= 1024 chars."""
    content = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
    if not match:
        raise ValueError(f"{skill_md} is missing YAML frontmatter (--- ... ---)")
    frontmatter = cvlib.yaml.safe_load(match.group(1))
    if not isinstance(frontmatter, dict):
        raise ValueError(f"{skill_md} frontmatter must be a YAML mapping")
    name = frontmatter.get("name")
    desc = frontmatter.get("description")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{skill_md} frontmatter missing 'name'")
    if not isinstance(desc, str) or not desc.strip():
        raise ValueError(f"{skill_md} frontmatter missing 'description'")
    if len(desc.strip()) > 1024:
        raise ValueError(f"{skill_md} description exceeds 1024 chars ({len(desc.strip())})")


def ensure_private_not_tracked(repo_root: Path) -> None:
    """Abort if git is tracking any private CV data files other than .gitkeep."""
    if not (repo_root / ".git").exists():
        return
    proc = subprocess.run(
        ["git", "ls-files", "cv-tailor/data/private"],
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode != 0:
        return
    tracked = [
        line.strip()
        for line in proc.stdout.splitlines()
        if line.strip() and line.strip() != "cv-tailor/data/private/.gitkeep"
    ]
    if tracked:
        raise RuntimeError(
            "Refusing to package: private data files are tracked by git:\n- "
            + "\n- ".join(tracked)
        )


def _should_skip(rel_path: Path, include_private: bool) -> bool:
    parts = rel_path.parts
    if "__pycache__" in parts or rel_path.suffix in (".pyc", ".pyo"):
        return True
    if rel_path.name == ".DS_Store":
        return True
    if "build" in parts or "dist" in parts:
        return True
    if not include_private and len(parts) >= 3 and parts[:2] == ("data", "private"):
        return rel_path.name != ".gitkeep"
    return False


def build_package(
    out_dir: Path = DEFAULT_OUT_DIR,
    include_private: bool = False,
    from_env: bool = False,
    skill_dir: Path = SKILL_DIR,
    repo_root: Path = REPO_ROOT,
) -> Path:
    """Build dist/cv-tailor.zip or dist/cv-tailor-private.zip and return its path."""
    validate_skill_frontmatter(skill_dir / "SKILL.md")
    ensure_private_not_tracked(repo_root)

    env_source_dir: Optional[Path] = None
    if include_private:
        if from_env:
            resolved_dir, source = cvlib.resolve_data_dir(skill_dir=skill_dir)
            if source != "env" or not (resolved_dir / "profile.yaml").is_file():
                raise ValueError(
                    "--from-env requires CV_DATA_DIR (in environment or .env) pointing to a directory with profile.yaml"
                )
            env_source_dir = resolved_dir
        else:
            private_dir = skill_dir / "data" / "private"
            if not (private_dir / "profile.yaml").is_file():
                raise ValueError(
                    f"--private requires {private_dir / 'profile.yaml'} to exist (or pass --from-env)"
                )

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_name = "cv-tailor-private.zip" if include_private else "cv-tailor.zip"
    zip_path = out_dir / zip_name

    # When --from-env is active, exclude local data/private/* and inject CV_DATA_DIR into data/private/ instead.
    copy_local_private = include_private and not from_env

    archived_files: List[str] = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(skill_dir.rglob("*")):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(skill_dir)
            if _should_skip(rel, include_private=copy_local_private):
                continue
            arcname = str(Path("cv-tailor") / rel)
            zf.write(file_path, arcname)
            archived_files.append(arcname)

        if env_source_dir is not None:
            for file_path in sorted(env_source_dir.rglob("*")):
                if not file_path.is_file() or file_path.name == ".DS_Store":
                    continue
                rel = file_path.relative_to(env_source_dir)
                arcname = str(Path("cv-tailor") / "data" / "private" / rel)
                zf.write(file_path, arcname)
                archived_files.append(arcname)

    print(f"Built {zip_path} ({len(archived_files)} files, {zip_path.stat().st_size} bytes)")
    for name in archived_files:
        print(f"  {name}")
    return zip_path


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Package cv-tailor into a distributable ZIP.")
    parser.add_argument("--private", action="store_true", help="Bundle private YAML data into cv-tailor-private.zip.")
    parser.add_argument("--from-env", action="store_true", help="Copy private data from CV_DATA_DIR into the private ZIP.")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR), help="Output directory (default: dist/).")
    args = parser.parse_args(argv)

    if args.from_env and not args.private:
        parser.error("--from-env must be used with --private")

    build_package(
        out_dir=Path(args.out_dir),
        include_private=args.private,
        from_env=args.from_env,
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
