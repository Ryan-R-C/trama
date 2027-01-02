## 7. Aprovação

**RN-501 — Três portões.** [Q 4.1] Spec, plano e PR DEVEM ter aprovação humana antes de o fluxo seguir.

**RN-502 — Quem aprova.** [Q 4.2] Só o dono do projeto aprova localmente. No GitHub, só quem tem papel de mantenedor ou admin no scaffold.

**RN-503 — Skill de aprovação.** [Q 4.3] A skill de aprovação (`trama-approve`, no plugin `approve`) DEVE manter `disable-model-invocation: true` e NÃO DEVE rodar `trama approve`, nem por injeção de contexto (`!`) nem por `allowed-tools`: as permissões da sessão o negam (RN-509). Ela DEVE mostrar ao humano o comando exato para rodar no próprio terminal (`uv run --project tools/trama trama approve <spec|plan|pr> <caminho>` dentro de um scaffold; `trama approve …` onde o CLI está instalado, RN-912) e o estado atual da aprovação. O modelo continua sem nunca escrever o arquivo de aprovação. (Mudado em 19/12/2026: antes a skill DEVIA rodar `trama approve` por injeção de contexto, o que o `.claude/settings.json` do template bloqueia.)

**RN-504 — CLI de aprovação.** `trama approve <kind> <documento>` DEVE gravar um arquivo novo (nunca sobrescrever um antigo), com `approved_by` tirado do `git config` e `source = LOCAL`. O comando PODE ser rodado direto no seu terminal.

**RN-505 — Invalidação.** [Q 4.5] Uma aprovação vale enquanto o hash do documento atual for igual ao `sha256` gravado. Vale a aprovação mais recente com hash igual.

**RN-506 — Sem aprovação parcial.** [Q 4.6] Um plano é aprovado inteiro. Tarefa que fica de fora vai para um plano novo, que passa pelo portão 2.

**RN-507 — Prova de que foi humano.** [Q 4.7] O CI (`trama verify-approvals`) DEVE recusar o PR quando uma aprovação: (a) foi criada num commit cujo autor é um bot e não tem `event_id`; (b) tem `event_id` que não corresponde a um evento de rótulo `trama:approved` feito por mantenedor; ou (c) tem hash diferente do documento.

**RN-508 — Aprovação no GitHub.** [Q 4.4] Quando um mantenedor põe `trama:approved` num PR de spec ou de plano do scaffold, um workflow sem modelo DEVE conferir o papel de quem pôs o rótulo, rodar `trama approve` com `source = GITHUB_LABEL` e o `event_id`, e fazer o commit do arquivo.

**RN-509 — O agente não aprova.** O agente NÃO DEVE criar, editar ou apagar arquivos em `.trama/approvals/`, nem chamar `trama approve` por ferramenta. Permissões, hook (RN-703) e CI (RN-507) aplicam essa regra em camadas.

**RN-510 — Escopo gravado na aprovação.** A aprovação de um plano DEVE gravar o campo `scope` com os globs de cada tarefa, para que os hooks leiam o escopo sem precisar interpretar YAML.
