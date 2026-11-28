#!/usr/bin/env python3
"""Unit tests for cv-tailor scripts and packaging."""

from __future__ import annotations

import copy
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "cv-tailor" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(REPO_ROOT))

import ats_check  # noqa: E402
import cvlib  # noqa: E402
import package_skill  # noqa: E402
import render_cv  # noqa: E402


class TestLatexEscape(unittest.TestCase):
    def test_escapes_special_chars_and_bold(self) -> None:
        raw = "Cut cost by 31% & saved $140K_yr #1 {fast} ~ ^ \\path **A & B**"
        escaped = cvlib.latex_escape(raw)
        self.assertIn(r"31\%", escaped)
        self.assertIn(r"\&", escaped)
        self.assertIn(r"\$140K\_yr", escaped)
        self.assertIn(r"\#1", escaped)
        self.assertIn(r"\{fast\}", escaped)
        self.assertIn(r"\textasciitilde{}", escaped)
        self.assertIn(r"\textasciicircum{}", escaped)
        self.assertIn(r"\textbackslash{}path", escaped)
        self.assertIn(r"\textbf{A \& B}", escaped)


class TestDataDirResolution(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.skill_dir = self.tmp / "cv-tailor"
        (self.skill_dir / "data" / "sample").mkdir(parents=True)
        (self.skill_dir / "data" / "private").mkdir(parents=True)
        (self.skill_dir / "data" / "sample" / "profile.yaml").write_text("name: Sample\n", encoding="utf-8")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def test_sample_fallback(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            data_dir, source = cvlib.resolve_data_dir(skill_dir=self.skill_dir)
            self.assertEqual(source, "sample")
            self.assertEqual(data_dir, (self.skill_dir / "data" / "sample").resolve())

    def test_private_beats_sample(self) -> None:
        (self.skill_dir / "data" / "private" / "profile.yaml").write_text("name: Private\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {}, clear=True):
            data_dir, source = cvlib.resolve_data_dir(skill_dir=self.skill_dir)
            self.assertEqual(source, "private")
            self.assertEqual(data_dir, (self.skill_dir / "data" / "private").resolve())

    def test_env_beats_private(self) -> None:
        env_dir = self.tmp / "external-data"
        env_dir.mkdir()
        (self.skill_dir / "data" / "private" / "profile.yaml").write_text("name: Private\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"CV_DATA_DIR": str(env_dir)}, clear=True):
            data_dir, source = cvlib.resolve_data_dir(skill_dir=self.skill_dir)
            self.assertEqual(source, "env")
            self.assertEqual(data_dir, env_dir.resolve())


class TestLibraryAndRendering(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_dir = REPO_ROOT / "cv-tailor" / "data" / "sample"
        self.lib = cvlib.load_library(self.sample_dir)
        self.default_sel = cvlib.load_yaml_file(self.sample_dir / "selections" / "default.yaml")

    def test_sample_library_validates(self) -> None:
        errors = cvlib.validate_library(self.lib)
        self.assertEqual(errors, [])

    def test_template_has_no_percent_tokens(self) -> None:
        raw = render_cv.TEMPLATE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("%%", raw)
        self.assertIn("% CV:PAPER", raw)
        self.assertIn("% CV:PDFMETA", raw)
        self.assertIn("% === CV:BODY:BEGIN ===", raw)
        self.assertIn("% === CV:BODY:END ===", raw)

    def test_render_default_selection(self) -> None:
        tex = render_cv.render_cv_tex(self.lib, self.default_sel)
        self.assertIn("Alex Morgan", tex)
        self.assertNotIn("Your Name", tex)
        self.assertIn("pdfauthor={Alex Morgan}", tex)
        self.assertIn("% CV:PAPER", tex)
        self.assertIn("% CV:PDFMETA", tex)
        self.assertIn("% === CV:BODY:BEGIN ===", tex)
        self.assertIn("% === CV:BODY:END ===", tex)
        paper_lines = [line for line in tex.splitlines() if "% CV:PAPER" in line]
        self.assertEqual(len(paper_lines), 1)
        self.assertIn("a4paper", paper_lines[0])
        for heading in (
            r"\cvSection{Summary}",
            r"\cvSection{Experience}",
            r"\cvSection{Projects}",
            r"\cvSection{Skills}",
            r"\cvSection{Education}",
            r"\cvSection{Achievements \& Certifications}",
        ):
            self.assertIn(heading, tex)
        self.assertNotIn(r"\cvSection{References}", tex)

        body = tex.split(r"\begin{document}", 1)[1].split(r"\end{document}", 1)[0]
        # Ensure no unescaped '&' or '%' appears in the document body (ignoring CV:BODY marker comments)
        body_no_markers = "\n".join(
            line for line in body.splitlines() if not line.strip().startswith("% === CV:BODY:")
        )
        self.assertIsNone(re.search(r"(?<!\\)&", body_no_markers))
        self.assertIsNone(re.search(r"(?<!\\)%", body_no_markers))

    def test_letter_paper(self) -> None:
        letter_lib = copy.deepcopy(self.lib)
        letter_lib["profile"]["paper"] = "letter"
        tex = render_cv.render_cv_tex(letter_lib, self.default_sel)
        paper_lines = [line for line in tex.splitlines() if "% CV:PAPER" in line]
        self.assertEqual(len(paper_lines), 1)
        self.assertIn("letterpaper", paper_lines[0])
        self.assertNotIn("a4paper", paper_lines[0])

    def test_missing_marker_raises(self) -> None:
        raw = render_cv.TEMPLATE_PATH.read_text(encoding="utf-8")
        broken = raw.replace("% === CV:BODY:BEGIN ===", "% missing begin").replace(
            "% === CV:BODY:END ===", "% missing end"
        )
        with self.assertRaises(ValueError):
            render_cv.render_cv_tex(self.lib, self.default_sel, template_text=broken)

    def test_referees_modes(self) -> None:
        # Default / omitted meta.referees should omit References even if listed in sections
        omit_sel = copy.deepcopy(self.default_sel)
        omit_sel["meta"].pop("referees", None)
        omit_sel["sections"] = omit_sel["sections"] + ["referees"]
        tex_default = render_cv.render_cv_tex(self.lib, omit_sel)
        self.assertNotIn(r"\cvSection{References}", tex_default)

        # Explicit include renders named referee details
        inc_sel = copy.deepcopy(self.default_sel)
        inc_sel["meta"]["referees"] = "include"
        inc_sel["sections"] = inc_sel["sections"] + ["referees"]
        inc_sel["referees"] = ["ref-1"]
        tex_inc = render_cv.render_cv_tex(self.lib, inc_sel)
        self.assertIn(r"\cvSection{References}", tex_inc)
        self.assertIn("Jordan Chen", tex_inc)

        # Explicit on_request renders standard line
        req_sel = copy.deepcopy(self.default_sel)
        req_sel["meta"]["referees"] = "on_request"
        req_sel["sections"] = req_sel["sections"] + ["referees"]
        tex_req = render_cv.render_cv_tex(self.lib, req_sel)
        self.assertIn("References available upon request.", tex_req)

    def test_unknown_skill_raises(self) -> None:
        bad_sel = copy.deepcopy(self.default_sel)
        bad_sel["skills"].append({"group": "Imaginary", "items": ["ElixirMagic"]})
        with self.assertRaises(ValueError) as ctx:
            render_cv.render_cv_tex(self.lib, bad_sel)
        self.assertIn("ElixirMagic", str(ctx.exception))

    def test_unknown_experience_id_raises(self) -> None:
        bad_sel = copy.deepcopy(self.default_sel)
        bad_sel["experience"].append({"id": "exp-nonexistent", "bullets": ["b1"]})
        with self.assertRaises(ValueError):
            render_cv.render_cv_tex(self.lib, bad_sel)

    def test_bad_bullet_from_raises(self) -> None:
        bad_sel = copy.deepcopy(self.default_sel)
        bad_sel["experience"][0]["bullets"] = [{"from": "b999", "text": "Edited"}]
        with self.assertRaises(ValueError):
            render_cv.render_cv_tex(self.lib, bad_sel)


class TestAtsCheck(unittest.TestCase):
    def test_boundary_safe_keyword_matching(self) -> None:
        jd = "We need C++, Node.js, and Go expertise."
        kws = ats_check.extract_jd_keywords(jd)
        self.assertIn("C++", kws)
        self.assertIn("Node.js", kws)
        self.assertIn("Go", kws)

        # 'good' must NOT match 'Go'
        score_false = ats_check.score_keywords(["Go"], "A good engineer using Java.")
        self.assertEqual(score_false["matched_count"], 0)

        score_true = ats_check.score_keywords(["C++", "Node.js", "Go"], "Built APIs in Go, Node.js, and C++.")
        self.assertEqual(score_true["coverage_pct"], 100.0)


class TestPackaging(unittest.TestCase):
    def test_public_zip_excludes_private_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            skill_copy = tmp / "cv-tailor"
            shutil.copytree(REPO_ROOT / "cv-tailor", skill_copy)
            secret_file = skill_copy / "data" / "private" / "profile.yaml"
            secret_file.parent.mkdir(parents=True, exist_ok=True)
            (secret_file.parent / ".gitkeep").touch()
            secret_file.write_text("name: Secret Person\n", encoding="utf-8")

            out_dir = tmp / "dist"
            zip_path = package_skill.build_package(
                out_dir=out_dir,
                include_private=False,
                skill_dir=skill_copy,
                repo_root=tmp,
            )
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = zf.namelist()
            self.assertNotIn("cv-tailor/data/private/profile.yaml", names)
            self.assertIn("cv-tailor/data/private/.gitkeep", names)
            self.assertIn("cv-tailor/SKILL.md", names)


if __name__ == "__main__":
    unittest.main()
