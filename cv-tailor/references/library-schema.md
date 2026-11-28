# Career Library & Selection YAML Schema

All library files live in the active data directory (`CV_DATA_DIR`, `cv-tailor/data/private/`, or `cv-tailor/data/sample/`).
Write **plain text** in YAML—do **not** pre-escape LaTeX characters like `%`, `&`, or `_`. The renderer escapes all LaTeX special characters automatically and supports only `**bold**` inline markup.

---

## 1. Library Files

### `profile.yaml`
```yaml
name: Alex Morgan
headline: Senior Software Engineer
location: Seattle, WA (Open to Remote)
email: alex.morgan@example.com
phone: "+1-555-0148"
paper: a4              # a4 | letter (default: a4)
links:
  - label: GitHub
    url: https://github.com/alexmorgan-example
  - label: LinkedIn
    url: https://linkedin.com/in/alexmorgan-example
summaries:
  - id: sum-backend
    tags: [backend, distributed-systems, go, python]
    text: >-
      Backend software engineer with 7+ years designing high-throughput APIs
      and event-driven pipelines in Go and Python.
```

### `experience.yaml`
Top-level YAML list of roles:
```yaml
- id: exp-novaledger
  title: Senior Software Engineer
  company: NovaLedger Systems
  location: Seattle, WA
  start: "2022-04"     # YYYY-MM
  end: "present"       # YYYY-MM or "present"
  priority: 1          # 1 (highest) to 3
  tags: [backend, distributed-systems, go, kafka]
  bullets:
    - id: b1
      tags: [architecture, go, latency]
      text: "Re-architected settlement ingestion pipeline in Go, reducing p99 latency from 180ms to 42ms at 14,000 req/s."
      metric: "p99 180ms -> 42ms; 14,000 req/s"
```

### `projects.yaml`
Top-level YAML list:
```yaml
- id: prj-traceweaver
  name: TraceWeaver
  role: Creator & Maintainer
  url: https://github.com/alexmorgan-example/traceweaver
  start: "2023-01"
  end: "present"
  tech: [Go, OpenTelemetry, gRPC]
  tags: [observability, open-source, go]
  bullets:
    - id: b1
      tags: [opentelemetry, performance]
      text: "Built lightweight OpenTelemetry tail-sampling proxy in Go supporting 25,000 spans/s per node."
```

### `education.yaml`
Top-level YAML list:
```yaml
- id: edu-bsc
  degree: B.S. in Computer Science
  institution: Pacific Northwest University
  location: Portland, OR
  start: "2013-09"
  end: "2017-06"
  grade: "GPA: 3.8/4.0"
  details:
    - "Dean's List (6 semesters); Capstone in Distributed Consensus."
```

### `skills.yaml`
Mapping with `groups`:
```yaml
groups:
  - id: grp-lang
    name: Languages
    items:
      - name: Python
        aliases: [Py, Python 3]
        level: expert
      - name: Go
        aliases: [Golang]
        level: expert
```

### `achievements.yaml`
Top-level YAML list (`type`: `award | certification | publication | other`):
```yaml
- id: ach-aws-sap
  type: certification
  title: AWS Certified Solutions Architect -- Associate
  issuer: Amazon Web Services
  date: "2023-08"
  url: https://aws.amazon.com/verification/example
  text: "Validated cloud architecture, IAM security, and multi-region resilience."
  tags: [aws, cloud]
```

### `referees.yaml`
Top-level YAML list:
```yaml
- id: ref-1
  name: Jordan Chen
  title: Staff Engineering Manager
  organization: NovaLedger Systems
  email: jordan.chen@example.com
  phone: "+1-555-0192"
  relationship: Direct manager (2022--2025)
```

---

## 2. Selection File (`selections/default.yaml` or `build/<slug>/selection.yaml`)

```yaml
meta:
  target_role: Senior Backend Engineer
  company: ExampleCorp
  page_limit: 1
  referees: omit         # omit (default) | include | on_request

headline: Senior Backend & Distributed Systems Engineer  # optional override
summary:
  id: sum-backend        # or {text: "...", based_on: sum-backend}

sections:
  - summary
  - experience
  - projects
  - skills
  - education
  - achievements
  # - referees           # optional; rendered only if meta.referees != omit

experience:
  - id: exp-novaledger
    bullets:
      - b1
      - from: b2
        text: "Truthfully rephrased bullet preserving original facts and metrics."

projects:
  - id: prj-traceweaver
    bullets: [b1]

skills:
  - group: Languages
    items: [Go, Python]  # Every item must match a name or alias in skills.yaml

education: [edu-bsc]
achievements: [ach-aws-sap]
referees: [ref-1]        # Rendered only when meta.referees == include
```
