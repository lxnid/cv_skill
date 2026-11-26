# `cv-tailor` — ATS-Friendly LaTeX CV Tailoring Skill

An open-source, publishable **Agent Skill** (`SKILL.md` standard) for **Claude Code**, **Claude.ai / Claude Desktop / Mobile**, and other skill-compatible agents.

`cv-tailor` separates **layout** from **career data**:
- A single, locked, ATS-parsable **LaTeX template** (`cv-tailor/assets/template/cv-template.tex`) that compiles standalone as-is in Overleaf or `pdflatex`, and is compiled exclusively via LaTeX (`pdflatex`, `xelatex`, `lualatex`, `latexmk`, or `tectonic`) to PDF.
- A structured **YAML career library** (`experience`, `projects`, `skills`, `education`, `achievements`, `referees`, and `profile` summaries) stored outside the template.
- **Role-based tailoring scripts & guides** that cherry-pick and truthfully reframe items from your library for a target job description without ever fabricating facts or breaking template geometry.

---

## Repository & Privacy Model

This repository ships with a fictional sample library (`cv-tailor/data/sample/`) for **Alex Morgan** so anyone can test, fork, and publish improvements without exposing personal data.

Your own career data is resolved in strict priority order by `cv-tailor/scripts/cvlib.py`:
1. **`CV_DATA_DIR`** environment variable (or defined in a git-ignored `.env` at the repo root) pointing to an external private directory containing your YAML files.
2. **`cv-tailor/data/private/`** (git-ignored except `.gitkeep`) if `profile.yaml` exists there.
3. **`cv-tailor/data/sample/`** (fictional fallback).

> [!IMPORTANT]
> Never commit real personal data or `.env` to a public fork. Both `.gitignore`, `package_skill.py`, and CI enforce that `cv-tailor/data/private/` contains no tracked files other than `.gitkeep`.

---

## Quick Start

### 1. Local Usage & Claude Code
1. Install the single Python dependency:
   ```bash
   python3 -m pip install --user pyyaml
   ```
2. Install a LaTeX engine (macOS example with Tectonic, or TeX Live / MacTeX):
   ```bash
   brew install tectonic
   ```
3. Add your own career library using one of two methods:
   - **Option A (in-repo private folder):**
     ```bash
     cp -R cv-tailor/data/sample/* cv-tailor/data/private/
     ```
     Edit the YAML files in `cv-tailor/data/private/`.
   - **Option B (external folder via `.env`):**
     ```bash
     cp .env.example .env
     # Set CV_DATA_DIR=/absolute/path/to/your-cv-data in .env
     ```
4. Validate, render, and compile your default CV:
   ```bash
   python3 cv-tailor/scripts/cvlib.py info
   python3 cv-tailor/scripts/cvlib.py validate
   python3 cv-tailor/scripts/render_cv.py --out build/default/cv.tex
   python3 cv-tailor/scripts/compile_cv.py build/default/cv.tex --max-pages 1
   ```
5. Symlink or copy `cv-tailor/` into `~/.claude/skills/cv-tailor` (or `.claude/skills/cv-tailor`) to use it directly in Claude Code.

### 2. Claude.ai / Claude Desktop / Mobile App
- **Public / Sample Skill ZIP:** Run `python3 package_skill.py` to build `dist/cv-tailor.zip` (excludes `data/private/`).
- **Personal Skill ZIP (with your private data bundled):**
  ```bash
  python3 package_skill.py --private
  # Or package directly from CV_DATA_DIR:
  python3 package_skill.py --private --from-env
  ```
  Upload the resulting `dist/cv-tailor-private.zip` under **Claude.ai → Settings → Capabilities → Skills**. Uploaded skills sync to the Claude mobile app automatically.

> [!NOTE]
> See [docs/hosting-and-mobile.md](docs/hosting-and-mobile.md) for a detailed feasibility analysis and critique of using a hosted GitHub repo vs. ZIP uploads vs. Claude Code on the web for mobile PDF generation.

---

## Sample PDF & Verification

No pre-built PDFs are committed to the repository (`*.pdf` is git-ignored). You can generate the sample PDF locally with `render_cv.py` + `compile_cv.py`, or inspect the compiled sample and tailored backend-engineer PDFs produced as downloadable workflow artifacts on every CI run (`.github/workflows/ci.yml`).

---

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
python3 cv-tailor/scripts/ats_check.py --jd examples/jd-backend-engineer.txt --selection examples/tailored-backend-engineer.yaml --base cv-tailor/data/sample/selections/default.yaml
python3 package_skill.py
```

---

## License

[MIT](LICENSE)
