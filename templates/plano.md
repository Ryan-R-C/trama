---
id: "NNN"
titulo: <título do plano>
spec_sha256: <sha-256 do documento de spec aprovado, normalizado LF>
rn: [RN-01]
tarefas:
  - id: T-NNN-1
    titulo: <o que esta tarefa entrega>
    camada: service
    arquivos: [app/services/exemplo_service.py, tests/services/test_exemplo_service.py]
    aceite: ["<critério verificável>"]
    testes: [test_rn01_<nome_do_teste>]
riscos: ["<risco principal e a mitigação>"]
---

# Plano <NNN> — <título>

Contexto em até uma página: por que este plano existe, qual decisão da spec ele
materializa e o que fica explicitamente de fora (ver `03-fora-de-escopo.md`).

Cada tarefa toca uma única camada (model | repository | service | controller |
view) e declara os arquivos permitidos — glob aceito. É essa lista que o hook de
escopo libera para edição naquela tarefa.
