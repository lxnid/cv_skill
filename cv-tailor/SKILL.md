---
name: cv-tailor
description: >-
  Tailor ATS-friendly LaTeX CVs and resumes to a target job description by
  cherry-picking and truthfully reframing verified entries from a structured
  YAML career library. Also generates a default CV, adds entries to the
  library, and always compiles the final output via LaTeX to PDF.
---

# CV Tailor

Generate ATS-compliant, design-locked LaTeX CVs from a structured YAML career library (`profile.yaml`, `experience.yaml`, `projects.yaml`, `education.yaml`, `skills.yaml`, `achievements.yaml`, `referees.yaml`).

> **Non-negotiable rules:**
> 1. **Always LaTeX → PDF:** Never produce a CV PDF via HTML, CSS, Markdown converters, or DOCX.
> 2. **Strict truthfulness:** Never invent employers, titles, dates, skills, certifications, or metrics.
> 3. **Locked template:** Never alter the preamble, margins, or font sizes of `assets/template/cv-template.tex`, and never inject `\vspace` or `\small`/`\scalebox` hacks in generated content. Fit pages by curating content.

## Workflow

### 1. Inspect Active Data Source
Run `cvlib.py info` from the skill directory (or repo root using the skill's `scripts/` path):
```bash
python3 scripts/cvlib.py info
```
- Resolution order: `CV_DATA_DIR` (env or repo `.env`) → `data/private/` → `data/sample/`.
- If `source` is `sample`, immediately inform the user that the fictional sample library (**Alex Morgan**) is active and explain how to supply private data (`data/private/` or `CV_DATA_DIR`).

### 2. Mode Selection
- **Default CV (no JD provided):** Render `selections/default.yaml` directly:
  ```bash
  python3 scripts/render_cv.py --out build/default/cv.tex
  python3 scripts/compile_cv.py build/default/cv.tex --max-pages 1
  ```
- **Add to library ("add this project/role/skill to my library"):**
  - Validate against [references/library-schema.md](references/library-schema.md).
  - If running locally with writable data, update the appropriate YAML file in the active data dir and run `python3 scripts/cvlib.py validate`.
  - If running in a read-only environment (e.g., Claude.ai / mobile chat), output the validated YAML block cleanly so the user can paste it into their private library.
- **Tailor CV to a Job Description:** Continue to Steps 3–8.

### 3. Analyze the Job Description
Follow [references/tailoring-guide.md](references/tailoring-guide.md) to extract:
- Must-have technical & domain requirements
- Nice-to-have skills and tools
- Exact ATS keywords (preserve canonical spellings like `Node.js`, `C++`, `CI/CD`, `Go`)
- Target seniority and role archetype (e.g., Backend, Platform, Full-Stack)

### 4. Gap Check (Pause Once)
Compare extracted must-haves against the YAML career library.
- If all must-haves are covered, proceed immediately.
- If any must-have has **no evidence** in the library, list those gaps concisely and ask the user once whether they have unrecorded experience to confirm or want to proceed without them.
- **Skip this pause** if the user wrote `"proceed as-is"`, `"no questions"`, or `"one-shot"`.

### 5. Build Tailored Selection YAML
Write `build/<company-role>/selection.yaml` following [references/library-schema.md](references/library-schema.md) and [references/ats-guidelines.md](references/ats-guidelines.md):
- Set `meta.page_limit`: `1` by default (`2` only for >8–10 years of dense relevant experience).
- Set `meta.referees: omit` by default and omit `referees` from `sections` (never render an empty or `"References available upon request."` section unless the user explicitly asks for `include` or `on_request`).
- **Always include all entries from `education.yaml`** (e.g., both university degree and secondary qualifications such as G.C.E. A-Levels / IAL) unless the user explicitly asks to drop one. Never drop education entries to save space—trim secondary projects, older bullets, or achievements instead.
- Only include roles from `experience.yaml` under Experience; never promote entries from `projects.yaml` into Experience.
- Cherry-pick roles, projects, and bullets by JD relevance, recency, and `priority`.
- When reframing a bullet for JD alignment, use `{from: <bullet_id>, text: "..."}` and preserve every underlying fact, number, and scope.
- Include only skills that exist (by `name` or `aliases`) in `skills.yaml` (`render_cv.py` enforces this).

### 6. Render, Compile, and Fit Page Budget
```bash
python3 scripts/render_cv.py --selection build/<company-role>/selection.yaml --out build/<company-role>/cv.tex
python3 scripts/compile_cv.py build/<company-role>/cv.tex --max-pages 1
```
- If `compile_cv.py` reports **over page limit** or **Overfull \hbox** warnings: trim lower-relevance bullets, older projects, or secondary skills in `selection.yaml`, re-render, and re-compile. Never tweak template spacing.
- Name the final delivered PDF `Firstname_Lastname_CV_<Company>.pdf` when presenting to the user.

### 7. ATS Verification & Delivery
Save the JD to `build/<company-role>/jd.txt` and run:
```bash
python3 scripts/ats_check.py --jd build/<company-role>/jd.txt --selection build/<company-role>/selection.yaml --base <data-dir>/selections/default.yaml
```
Deliver:
1. Compiled PDF (when LaTeX is available) + `.tex` source.
2. Concise tailoring report: ATS keyword coverage (and delta vs. default), missing JD keywords (honestly flagged), and selected library items.

### 8. When No LaTeX Compiler Is Available (`exit 2`)
See [references/latex-and-compile.md](references/latex-and-compile.md):
- If outbound network is permitted in the environment, attempt installing `tectonic` and re-run `compile_cv.py`.
- Otherwise, deliver the validated `.tex` file, the ATS report, and Overleaf / local compilation instructions. State explicitly that **no PDF was generated** because no LaTeX engine was available—never substitute a non-LaTeX PDF.
