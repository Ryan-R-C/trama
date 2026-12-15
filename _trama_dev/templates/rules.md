# Template de Regras de Negócio

## Regras de Negócio (RN-XXX)

### Formato
Cada regra segue o modelo abaixo:

| Campo | Descrição |
|---|---|
| **RN-XXX** | Identificador da regra (numeração sequencial) |
| **Regra** | Descrição completa da regra de negócio |
| **Exemplo** | Exemplo concreto de aplicação da regra |
| **Teste Esperado** | Nome do teste unitário que valida a regra |
| **Origem** | Fonte da regra: `entrevista` | `arquivo:LINHA` | `roadmap` |

---

## Exemplos de Padrões Comuns

### RN-01: Limite de Valor
- **Regra:** O campo `X` deve aceitar valores entre `MIN` e `MAX`.
- **Exemplo:** Limite de 1 a 50 itens por página.
- **Teste Esperado:** `test_rn01_limite_entre_1_e_50`
- **Origem:** `entrevista`

### RN-02: Campo Obrigatório
- **Regra:** O campo `X` é obrigatório e não pode ser nulo/vazio.
- **Exemplo:** Título do cartão é obrigatório.
- **Teste Esperado:** `test_rn02_titulo_obrigatorio`
- **Origem:** `arquivo:001`

### RN-03: Validação de Formato
- **Regra:** O campo `X` deve seguir formato `PADRÃO` (regex).
- **Exemplo:** Email deve seguir padrão `user@domain.com`.
- **Teste Esperado:** `test_rn03_valida_email`
- **Origem:** `roadmap`

---

## Instruções de Uso

1. Numeração sequencial: RN-01, RN-02, RN-03, ... (conforme ordem de aparição no briefing).
2. Cada regra deve ter **pelo menos um teste unitário** nomeado correspondente.
3. Salvar como `docs/spec/NNN-regras.md`.
4. Incluir no `Spec` Pydantic via `regras: List[RegraNegocio]`.
5. Validar com `trama validate spec <arquivo>`.
