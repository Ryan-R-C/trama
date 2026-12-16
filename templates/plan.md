---
id: "000"
title: ""
spec_sha256: "0000000000000000000000000000000000000000000000000000000000000000"
rn: []
tasks:
  - id: "T-000-1"
    title: ""
    layer: model
    files:
      - app/models/{slug}.py
    acceptance: []
    tests: []
risks: []
---

# Plan — {{ plan.title }}

**Spec**: {{ plan.spec_sha256 }} — each task covers a single layer and declares the allowed files (glob accepted).

## Tasks

{% for task in plan.tasks %}
### {{ task.id }} — {{ task.title }}
- **Layer**: {{ task.layer }}
- **Files**: {{ task.files | join(', ') }}
- **Acceptance**: {{ task.acceptance | join('; ') }}
- **Tests**: {{ task.tests | join(', ') }}
{% endfor %}

{% if plan.risks %}
## Risks
{% for risk in plan.risks %}
- {{ risk }}
{% endfor %}
{% endif %}