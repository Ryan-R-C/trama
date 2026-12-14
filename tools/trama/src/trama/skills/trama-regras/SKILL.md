# Skill: trama-regras

## Trigger
> Use quando precisar validar, extrair ou catalogar Regras de Negócio (RN) a partir de documentos, specs ou código existente.

## Comportamento
O skill `trama-regras` recebe um conjunto de arquivos (specs, códigos, documentação) e produz:
1. **Catálogo de RN** — lista estruturada de todas as regras encontradas, no formato `docs/spec/NNN-regras.md`.
2. **Gaps de cobertura** — quais RN esperadas (do roadmap ou briefing) não foram encontradas.
3. **RN duplicadas** — detecção de regras conflitantes ou idênticas.
4. **Atualização de `Spec` Pydantic** — os dados extraídos podem ser usados para preencher/atualizar um objeto `Spec`.

O skill deve:
- Ler arquivos dos tipos: `*.md`, `*.py`, `*.yaml`, `*.yml`, `*.json`.
- Extrair padrões que correspondam ao formato `RN-XXX: <descrição>` ou `### RN-XXX`.
- Validar cada RN extraída contra o contrato `RegraNegocio` Pydantic (já implantado na T-06).
- Reportar: total de RN encontradas, total de RN esperadas, lista de gaps, lista de duplicatas.
- Salvar o catálogo em `docs/spec/catalogo-rn-<data>.md`.

## Entrada Esperada
- Caminho para arquivo ou diretório contendo artefatos (`--path` ou `--dir`).
- Opcional: lista de RN esperadas (arquivo `docs/spec/expected-rn.md` ou inline).
- Opcional: modelo de linguagem para auxiliar extração (Sonnet, Haiku, Gemini, etc.).

## Saída Esperada
- Arquivo `docs/spec/catalogo-rn-<data>.md` com catálogo estruturado.
- Relatório no console com:
  - Total de RN encontradas
  - Total de RN esperadas
  - Gaps (RN esperadas não encontradas)
  - Duplicatas detectadas
- Opção `--save-catalog` para persistir o catálogo em disco.

## Exemplo de Uso

```bash
# Extrair RN da documentação existente
trama regras --dir docs/spec/

# Saída esperada no console:
# === Catálogo de Regras de Negócio ===
# RN-07: Coluna com limite N não aceita cartão N+1  [ENCONTRADA]
# RN-08: Limite máximo de 50 itens por cartão        [ENCONTRADA]
# RN-99: Nova regra inexistente                        [GAP]
# ------------------------------------------------
# Total encontradas: 2
# Total esperadas: 3
# Gaps: [RN-99]
# Duplicatas: 0

# Com catálogo salvo:
# ✅ Catálogo salvo em: docs/spec/catalogo-rn-20261214.md
```

## Dependências
- `tools/trama/src/trama/contracts/spec.py` (modelos `Spec` + `RegraNegocio` — T-06).
- Templates de regras (`_trama_dev/templates/rules.md` — T-07).
- Expressão regular ou parser para identificar padrões `RN-XXX` em texto.

## Notas
- A extração de RN de código fonte usa padrões comentários estilo `# RN-07:` ou `# Regra: RN-07`.
- No ambiente Windows nativo, execução via `uv run --project tools/trama` (sandbox desabilitado).
- O skill pode ser combinado com `trama-entrevista` (T-08) para iniciar um catálogo a partir de transcrições de reuniões.

## Próximos Passos (T-10 em diante)
- Implementar skill `trama-arquitetura` (T-10) para esqueleto fastapi-mvc + ADRs.
- Integrar validação gitleaks em saídas de texto que contenham padrões de secrets.
- Criar skill `trama-plano` (T-11) para geração de planos a partir de specs aprovadas.
