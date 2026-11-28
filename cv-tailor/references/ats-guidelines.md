# ATS & CV Standards Checklist

Every rendered CV must satisfy these layout, parsing, and content standards.

---

## 1. Layout & Structural Parsability
- **Single-column body only:** No multi-column (`multicol`), sidebars, text boxes, or `tabular`/`tabularx` layout grids that scramble reading order in ATS parsers.
- **Standard section headings:** Use clear, conventional headings recognized by ATS parsers:
  - `Summary`
  - `Experience`
  - `Projects`
  - `Skills`
  - `Education`
  - `Achievements & Certifications`
  - `References`
- **No graphics or icon fonts:** Do not embed profile photos, skill rating bars, logos, or `fontawesome` glyphs (icons often extract as broken unicode or missing spaces).
- **Contact info in document body:** Keep name, location, email, phone, and visible URLs in the main body—never inside `\pagestyle` headers/footers, which many parsers skip.
- **Text-extractable PDF with embedded fonts:** Compiled PDFs must allow clean copy-paste and `pdftotext` extraction (handled automatically by `glyphtounicode` under pdfTeX and native Unicode under XeTeX/LuaTeX/Tectonic).

---

## 2. Ordering, Dates & Formatting
- **Reverse-chronological order:** List Experience and Education from most recent to oldest. Include all entries from `education.yaml` (including secondary qualifications like G.C.E. A-Levels / IAL for students and early-career candidates) unless explicitly instructed otherwise.
- **Consistent date format:** Format `YYYY-MM` dates uniformly as `MMM YYYY` (e.g., `Mar 2021 -- Present`, `Jun 2019 -- Feb 2021`), right-aligned cleanly on the entry header line.
- **Page budget:**
  - **1 page** default for most candidates (<8–10 years relevant experience).
  - **2 pages** maximum for senior/staff/academic profiles with dense relevant history.
  - Never use 1.1 pages (a few dangling lines on page 2); tighten content to fit cleanly.
- **Default personal metadata omissions:** Unless the user or regional requirement explicitly requests them, omit photos, date of birth, marital status, nationality/ID numbers, and full street address (city + country/remote preference is enough).
- **Referees / References:** Default to `meta.referees: omit` and omit the `References` section completely—modern ATS CVs do not include `"References available upon request."` unless explicitly requested. Use `include` only when a job posting specifically asks for named referees.

---

## 3. Bullet & File Standards
- **Action verb + Task + Quantified Result:** Lead bullets with strong past-tense action verbs (or present tense for current ongoing work) and attach concrete metrics where verified.
- **No unescaped LaTeX characters or placeholders:** `cvlib.py` and `render_cv.py` escape `& % $ # _ { } ~ ^ \` automatically; never leave `TODO` or `[placeholder]` text in rendered output.
- **Output file naming:** Deliver compiled PDFs named `Firstname_Lastname_CV_<Company>.pdf` (or `Firstname_Lastname_CV.pdf` for the default CV).
