"""Skill trama-plano: Gera planos de implementação (Plan) a partir de uma Spec aprovada."""

import hashlib
from trama.contracts.spec import Spec
from trama.contracts.plan import Plan, Task


def generate_plan(spec: Spec, project_name: str = "MinhaAplicacao") -> Plan:
    """Gera um plano de tarefas estruturado por camada a partir de uma Spec."""
    tasks = []
    
    # Criar tarefas baseadas nas regras de negócio da spec
    for i, rn in enumerate(spec.regras, 1):
        task_id = f"T-{i:03d}-{i}"
        tasks.append(Task(
            id=task_id,
            titulo=f"Implementar regra {rn.id}: {rn.regra[:30]}",
            camada="model",
            arquivos=[f"src/{project_name.lower()}/models/{rn.id.lower()}.py"],
            aceite=[f"Atender {rn.id}: {rn.regra}"],
            testes=[f"tests/test_{rn.id.lower()}.py"]
        ))

    # SHA256 do spec (hash do JSON dump)
    spec_hash = hashlib.sha256(spec.model_dump_json().encode()).hexdigest()

    return Plan(
        id=f"001-{project_name.lower().replace(' ', '-')}",
        titulo=f"Plano para {project_name}",
        spec_sha256=spec_hash,
        rn=[rn.id for rn in spec.regras],
        tarefas=tasks,
        riscos=["Complexidade de validação de regras"]
    )
