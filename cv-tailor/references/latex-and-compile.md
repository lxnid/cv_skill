# LaTeX Template & Compilation Reference

---

## 1. Locked Template (`assets/template/cv-template.tex`)

`cv-template.tex` uses a locked, ATS-friendly **sans-serif** preamble compatible with **both** `pdflatex` (pdfTeX) and Unicode engines (`xelatex`, `lualatex`, `tectonic`) via `\usepackage{iftex}`:
- Under pdfTeX: loads `fontenc[T1]`, `inputenc[utf8]`, `helvet` (`scaled=0.92`, `\renewcommand{\familydefault}{\sfdefault}`), and `\input{glyphtounicode}\pdfgentounicode=1` for clean ATS text extraction.
- Under XeTeX / LuaTeX / Tectonic: loads `fontspec` with `TeX Gyre Heros` (`texgyreheros`, `Scale = 0.92`), matching Helvetica metrics with native Unicode text extraction.

### Template Markers
`cv-template.tex` is a valid standalone LaTeX document (you can upload and compile it directly in Overleaf using `pdfLaTeX` or `XeLaTeX`, or locally with `pdflatex` / `tectonic`). Instead of unescaped `%`-prefixed tokens—which LaTeX parses as comments if compiled directly—the renderer updates three comment-marked regions:
- `% CV:PAPER`: switches the `geometry` paper option between `a4paper` (default) and `letterpaper` (from `profile.yaml`)
- `% CV:PDFMETA`: sets `\hypersetup{pdftitle={...},pdfauthor={...}}` with escaped metadata
- `% === CV:BODY:BEGIN ===` / `% === CV:BODY:END ===`: replaces the placeholder body with generated CV macros

Never use `%` inside template placeholder tokens (LaTeX treats `%` as end-of-line comments).

### Template Macros
- `\cvHeader{Name}{Headline}{ContactBlock}` (supports `\\` to split contact info and links cleanly onto 2 lines)
- `\cvSection{Section Title}` (orphan-protected via `titlesec`)
- `\cvEntry{Role or Degree}{Date Range}{Organization}{Location}` (compact 1-line header)
- `\cvSubline{Text}` (muted detail/grade subline, e.g. under Education)
- `\cvProject{Project Name}{Tech Stack | URL}{Date Range}` (2-line header with right-aligned date and tech/link line below)
- `\begin{cvBullets} ... \end{cvBullets}` with `\cvBullet{Text}`
- `\cvSkillRow{Category}{Comma-separated skills}`

Never edit the preamble or inject spacing overrides (`\vspace`, `\small`, `\scalebox`, `\linespread`) during tailoring.

---

## 2. Page Budget Tuning

When `compile_cv.py` reports a page count above `--max-pages` or `Overfull \hbox` warnings:
1. Trim low-relevance bullets from older roles first.
2. Drop secondary projects or shorten project bullets from 2 to 1.
3. Trim lower-relevance skills or combine compact skill categories.
4. Omit low-impact achievements or condense summary to 2 lines.
5. Re-render and re-compile until page count `<= page_limit` and zero fatal/overfull issues remain.

---

## 3. Engine Selection & Fallbacks

`compile_cv.py` (`--engine auto`) searches in order:
1. `latexmk` (with `-pdf`)
2. `pdflatex` (run twice for clean cross-references/metadata)
3. `xelatex`
4. `lualatex`
5. `tectonic`

### Environment Matrix
- **Local macOS / Linux / Claude Code:** Install Tectonic (`brew install tectonic`) or TeX Live (`texlive-latex-recommended`, `texlive-latex-extra`, `texlive-fonts-recommended`, `lmodern`). On Debian/Ubuntu, `lmodern` is a separate package; without it `pdflatex` fails with `lmodern.sty not found`. `compile_cv.py` also runs `pdftotext` (from `poppler-utils`) when installed to verify the PDF text layer contains the candidate's name, email, and section headings.
- **Cloud Sandboxes (Claude.ai / Mobile):** TeX is typically not pre-installed. `compile_cv.py` returns exit code `2` (`compiler_unavailable`).
  - If outbound network access allows it, install Tectonic:
    ```bash
    curl --proto '=https' --tlsv1.2 -fsSL https://drop-sh.fullyjustified.net | sh
    ```
    Note: Tectonic's first run downloads TeX packages from its bundle mirror.
  - If network/install is blocked, deliver the `.tex` file + ATS report and instruct the user to compile via Overleaf (upload `.tex`, set compiler to `pdfLaTeX` or `XeLaTeX`) or locally with `compile_cv.py`. **Never** fall back to HTML/DOCX/browser PDF generation.
