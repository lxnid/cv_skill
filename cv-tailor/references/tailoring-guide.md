# Tailoring Guide

Use this process to turn a raw Job Description (JD) and the YAML career library into a truthful, high-signal `selection.yaml`.

---

## 1. JD Decomposition

Extract four buckets from the JD before looking at the library:
1. **Role & Seniority:** Exact target title, level expectations (scope, ownership, mentoring, architecture), and domain (e.g., fintech, SaaS, developer tooling).
2. **Must-Have Requirements:** Hard requirements appearing in "Requirements" / "Qualifications" or repeated across responsibilities.
3. **Nice-to-Have / Bonus Requirements:** Preferred qualifications and secondary tooling.
4. **Canonical ATS Keywords:** Exact spellings used in the JD (e.g., `Kubernetes`, `PostgreSQL`, `CI/CD`, `Node.js`, `C++`, `Go`, `gRPC`, `Terraform`).

---

## 2. Scoring & Cherry-Picking

Rank library items from `experience.yaml`, `projects.yaml`, `skills.yaml`, `achievements.yaml`, and `profile.yaml` (`summaries`):

1. **Headline & Summary:**
   - Pick the summary in `profile.yaml` whose `tags` best match the JD, or write a truthful `{text, based_on}` summary tailored to the target role without claiming unverified years or domains.
   - Optionally set a truthful `headline` override aligning with the role focus (e.g., `Senior Backend & Distributed Systems Engineer`).
2. **Experience Selection:**
   - Only include roles recorded in `experience.yaml`; never promote side/client entries from `projects.yaml` into Experience.
   - Include recent relevant roles with 3–5 bullets; compress older or less relevant roles to 1–2 bullets; omit irrelevant early roles when fitting 1 page.
   - Score each bullet by: `(JD keyword/skill overlap) + (priority weight) + (quantified impact)`.
3. **Projects Selection:**
   - Pick 1–3 projects that directly reinforce missing or under-represented JD themes (e.g., open-source tooling, distributed systems, ML pipelines). Drop projects before cutting core recent work experience if space is tight.
4. **Skills Selection:**
   - Group skills logically for the target role (e.g., `Languages`, `Backend & APIs`, `Data & Messaging`, `Cloud & DevOps`).
   - Put the strongest JD-matching skills first within each group.
   - Only list skills present (by `name` or `aliases`) in `skills.yaml`.
5. **Education & Achievements:**
   - **Always include all entries from `education.yaml`** (such as university degrees and G.C.E. A-Levels / IAL) unless the user explicitly asks to omit one; trim projects, achievements, or secondary bullets first when fitting 1 page.
   - Include relevant certifications (e.g., AWS, CKA) and measurable honors; omit unrelated achievements when tight on 1 page.
   - Keep `meta.referees: omit` by default (omit the `References` section unless named referees are explicitly requested).

---

## 3. Truthful Bullet Rewriting (`{from, text}`)

You may rephrase a bullet using `{from: <bullet_id>, text: "..."}` inside `selection.yaml` to mirror JD terminology and lead with relevant outcomes, subject to strict rules:

- **Allowed:**
  - Reordering clauses so the JD-relevant technology or outcome appears first.
  - Using the JD's equivalent canonical term when the underlying fact is identical (e.g., `Postgres` → `PostgreSQL`, `continuous integration` → `CI/CD`).
  - Combining a bullet's `text` and verified `metric` cleanly into Action + Task + Result format.
- **Forbidden:**
  - Changing numbers, percentages, team sizes, scale, or timeframes.
  - Adding a technology that was not used in that role or project.
  - Inflating role scope (e.g., turning "contributed to" into "architected and led org-wide").

---

## 4. Gap Check Protocol

Before finalizing `selection.yaml`, check every JD must-have against the library:
- **Covered:** Supported by `experience`, `projects`, `skills`, `education`, or `achievements`.
- **Adjacent / Transferable:** Similar concept (e.g., RabbitMQ vs. Kafka) — keep truthful; never rename one tool to another.
- **Missing:** No evidence anywhere in the library.

If any must-have is **Missing**:
- Ask the user **once** in a concise bulleted list whether they have unrecorded experience with those items (and if so, what they built/measured), or whether to proceed as-is.
- Skip the pause entirely if the user already specified `"proceed as-is"`, `"no questions"`, or `"one-shot"`.
