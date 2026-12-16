# PR — {{ pr.title }}

**Branch**: {{ pr.branch }}
**Based on**: {{ pr.base_branch }}
**Task**: {{ pr.task_id }}
**Plan**: {{ pr.plan_id }}
**Spec**: {{ pr.spec_id }}

## Description
{{ pr.description }}

## Changes
{% for change in pr.changes %}
- {{ change }}
{% endfor %}

## Acceptance
{% for criterion in pr.acceptance %}
- [ ] {{ criterion }}
{% endfor %}

## Tests
{% for test in pr.tests %}
- [ ] {{ test }}
{% endfor %}

---
**Approved by**: {{ pr.approved_by }}
**Approved at**: {{ pr.at }}
**SHA-256**: {{ pr.sha256 }}