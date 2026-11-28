# Hosting, `.env` Injection, and Mobile Usage: Feasibility & Critique

This document evaluates the architecture choices for running `cv-tailor` across local machines, a public GitHub repository, Claude.ai web, and the Claude mobile app.

---

## 1. Using `.env` for Data Injection

**Why `.env` should hold a path, not CV data:**
A `.env` file stores flat key-value strings (API keys, folder paths). Storing multi-role work histories, tagged bullets, projects, and skill taxonomies inside `.env` variables would be brittle, unreadable, and hard to validate.

**Chosen design:**
- Keep your career library as structured **YAML files** in a private folder (either `cv-tailor/data/private/` or an external directory).
- Use `.env` solely as an optional pointer: `CV_DATA_DIR=/absolute/path/to/my-cv-data`.
- Resolution order: `CV_DATA_DIR` (env or repo-root `.env`) → `cv-tailor/data/private/` → `cv-tailor/data/sample/`.

This keeps the public repo immediately runnable with fictional data while keeping your personal data completely separated from git history.

---

## 2. Feasibility of a Hosted GitHub Repo for Mobile Claude

### What Works and What Doesn't on the Claude Mobile App
1. **GitHub connector is read-only context, not an executable skill:**
   Connecting a GitHub repository inside a Claude.ai / mobile chat attaches repository files as reading context. It does **not** register `cv-tailor` as an installed Agent Skill, nor does it execute `render_cv.py` or `compile_cv.py` in a skill runtime.
2. **Skills on Claude.ai / Mobile are uploaded ZIPs:**
   To use `cv-tailor` natively inside the Claude mobile app, you package the skill as a ZIP (`python3 package_skill.py` or `--private` to bundle your private YAML files) and upload it in **Claude.ai → Settings → Capabilities → Skills**. Uploaded skills sync across web, desktop, and mobile.
3. **Key limitations of uploaded Skill ZIPs:**
   - **Library updates require re-packaging:** Every time you add a role, project, or metric to your private YAML library, you must re-run `python3 package_skill.py --private` and re-upload the ZIP.
   - **Per-session read-only skill files:** Edits Claude makes inside a chat container do not persist back to your uploaded skill ZIP or GitHub repo. In read-only cloud sessions, "add to library" mode outputs a validated YAML snippet for you to paste locally.

### The PDF Compilation Bottleneck on Mobile
- **Always-LaTeX requirement:** This skill deliberately forbids generating PDFs via HTML/CSS, WeasyPrint, or headless browsers, because those alter typography, spacing, and ATS text-layer behavior compared to the locked LaTeX template.
- **No TeX Live in standard Claude.ai sandboxes:** The standard Claude.ai / mobile code execution sandbox does not ship with `pdflatex`, `xelatex`, or TeX Live pre-installed.
- **Installing Tectonic at runtime is environment-dependent:** Downloading `tectonic` (and fetching its TeX Live bundle on first compile) requires outbound network access to `github.com` and `fullyjustified.net` / TeX bundle mirrors. In restricted or air-gapped sandboxes, this will fail.
- **Honest fallback when no compiler is available:** `compile_cv.py` exits with code `2` (`compiler_unavailable`). In that case, Claude delivers the validated `.tex` file, the ATS report, and clear Overleaf / local compilation instructions—never a non-LaTeX PDF.

### Recommended Mobile Workflow: Private Repo + Claude Code on the Web
If your priority is generating **compiled LaTeX PDFs directly from your phone**:
1. Create a **private fork/clone** of this repository containing your real YAML files in `cv-tailor/data/private/` (removing the private `.gitignore` rule only in that private repo, or keeping data in a private branch).
2. Run **Claude Code on the web** (accessible via the Claude mobile app / mobile browser, depending on your Anthropic plan) connected to that private repository.
3. Because Claude Code on the web runs inside a real Linux container with repository checkout, git commit/push capability, and package installation, it can run `render_cv.py`, install TeX Live or `tectonic`, compile the PDF, verify page count with `compile_cv.py`, and commit the resulting `.tex` / `.pdf` back to a branch.

---

## 3. Privacy & ATS Trade-Offs

- **Accidental commit risk:** Maintaining one repo for public open-source code and local private data creates a human-error risk of committing personal data. Mitigations in this repo: `.gitignore` rules for `.env` and `cv-tailor/data/private/*`, a pre-package git-tracked check in `package_skill.py`, and a CI check that fails if any private file (other than `.gitkeep`) is tracked.
- **Referee PII:** Referees' names, emails, and phone numbers are third-party personal data. Selections default to `referees: omit` (the `References` section is omitted completely) so referee contact details are never exposed unless explicitly requested (`referees: include`).
- **LaTeX vs. DOCX:** Single-column LaTeX PDFs with `glyphtounicode` (or Unicode XeTeX/Tectonic fonts) parse cleanly in modern ATS systems. However, a small number of legacy enterprise portals still prefer `.docx` uploads. Choosing LaTeX-only is an intentional design constraint prioritizing typographic consistency and reproducibility.
