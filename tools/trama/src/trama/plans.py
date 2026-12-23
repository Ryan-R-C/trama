"""T-11: plan creation (docs/plans/NNN-slug.md).

A plan comes from an approved spec: the spec hash goes to frontmatter,
each RN becomes a task with a single layer, up to 5 files (glob
accepted) and an expected test name per RN. The body explains context
in at most one page; the ``files`` list is what the scope hook allows
for editing.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import cast

from trama.contracts.plan import Plan, Task
from trama.contracts.spec import Spec
from trama.params import DEFAULTS

# Section 13 default; kept as an alias for compatibility.
MAX_FILES_PER_TASK = cast(int, DEFAULTS["MAX_FILES_PER_TASK"])
LAYERS = ["model", "repository", "service", "controller", "view"]

# File templates per layer (fastapi-mvc convention from roadmap).
FILES_PER_LAYER = {
    "model": ["app/models/{slug}.py", "tests/models/test_{slug}.py"],
    "repository": ["app/repositories/{slug}_repository.py"],
    "service": [
        "app/services/{slug}_service.py",
        "tests/services/test_{slug}_service.py",
    ],
    "controller": ["app/api/v1/{slug}.py", "tests/api/test_{slug}_api.py"],
    "view": ["app/templates/{slug}.html"],
}


def next_plan_number(plans_dir: Path) -> int:
    """Next plan number NNN based on existing plans (001 -> 002)."""
    if not plans_dir.exists():
        return 1
    highest = 0
    for path in plans_dir.glob("*.md"):
        match = re.match(r"^(\d{1,3})-", path.name)
        if match:
            highest = max(highest, int(match.group(1)))
    return highest + 1


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "plan"


def _sha256_document(texto: str) -> str:
    """SHA-256 hash of normalized document (LF, no trailing spaces)."""
    normalized = "\n".join(line.rstrip() for line in texto.splitlines())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _slug_from_rule(rn_id: str, rule: str) -> str:
    words = re.sub(r"[^a-z0-9\s]", "", rule.lower()).split()[:4]
    return _slugify("_".join(words)) or rn_id.lower()


def create_plan(
    spec: Spec,
    plans_dir: Path,
    title: str = "",
    max_files_per_task: int | None = None,
) -> Plan:
    """Generate a valid Plan from an approved Spec.

    One task per business rule, in the first layer where the file mold
    fits within the file limit; the spec hash comes from the JSON
    canonical (same that ``trama validate`` would use).

    ``max_files_per_task`` comes from ``[params]`` in
    ``.trama/config.toml`` (spec section 13); ``None`` means the default.
    """
    limit = MAX_FILES_PER_TASK if max_files_per_task is None else max_files_per_task
    numero = next_plan_number(plans_dir)
    spec_hash = _sha256_document(spec.model_dump_json())

    tasks: list[Task] = []
    for i, rn in enumerate(spec.rules, 1):
        layer = LAYERS[min(i - 1, len(LAYERS) - 1)]
        slug = _slug_from_rule(rn.id, rn.rule)
        files = [a.format(slug=slug) for a in FILES_PER_LAYER[layer]]
        tasks.append(
            Task(
                id=f"T-{numero:03d}-{i}",
                title=rn.rule,
                layer=layer,
                files=files[:limit],
                acceptance=[rn.example],
                tests=[rn.expected_test],
            )
        )

    return Plan(
        id=f"{numero:03d}",
        title=title or spec.objectives[0],
        spec_sha256=spec_hash,
        rn=[rn.id for rn in spec.rules],
        tasks=tasks,
        risks=[],
    )


def render_plan_markdown(plan: Plan, context: str = "") -> str:
    """Serialize plan to Markdown with YAML frontmatter (T-06 format)."""
    from io import StringIO

    import yaml

    data = plan.model_dump(exclude_none=True)
    buf = StringIO()
    yaml.safe_dump(data, buf, sort_keys=False, allow_unicode=True, width=88)
    body = context.strip() or (
        f"# Plan {plan.id} — {plan.title}\n\n"
        f"Each task covers a single layer and declares the allowed files — "
        f"glob accepted. This is the list that the scope hook allows for editing."
    )
    return f"---\n{buf.getvalue()}---\n\n{body}\n"


def write_plan_file(plan: Plan, plans_dir: Path, context: str = "") -> Path:
    """Write docs/plans/NNN-slug.md and return the path."""
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan.id}-{_slugify(plan.title)}.md"
    path.write_text(render_plan_markdown(plan, context), encoding="utf-8")
    return path
