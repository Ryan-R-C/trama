## 3. Escopo

**RN-101 — Dois começos.** [Q 1.5] A Trama DEVE suportar dois começos: `NEW_PRODUCT`, a partir do template, e `ADOPTION`, para um projeto existente que ainda não usa IA. Depois da preparação, o fluxo é o mesmo nos dois.

**RN-102 — Dois repositórios públicos.** [Q 2.1, 2.2, 2.3] Todo produto DEVE ter dois repositórios públicos: o scaffold e o app. O app DEVE ficar na pasta `app/` do scaffold, com git próprio, e `app/` DEVE estar no `.gitignore` do scaffold. O scaffold NÃO DEVE conter código do app, e o app NÃO DEVE conter specs, planos ou aprovações; ele leva só um `AGENTS.md` curto que aponta para o scaffold [Q 2.4, 2.5].

**RN-103 — Sem código de aplicação no base.** [Q 2.7] O repositório base NÃO DEVE conter código de aplicação, preset ou esqueleto de stack. Ele contém skills, subagentes, hooks, templates de texto (inclusive de contratos de camadas) e o CLI. A stack de cada produto é escolhida na skill de arquitetura (RN-307).

**RN-104 — Ferramentas por fase.** [Q 8.1, 8.2, 8.3] Na fase 1 a Trama DEVE funcionar no Claude Code. Na fase 2 DEVE funcionar também no Codex e no GitHub Copilot. Cursor e Gemini CLI ficam para depois da 1.0.

**RN-105 — Idiomas.** [Q 1.7, 1.8, 1.9] Skills, CLI, código, README e AGENTS.md DEVEM estar em inglês. Os documentos que as skills geram num projeto (spec, planos, ADRs, revisões) DEVEM usar o idioma `DOCS_LANGUAGE` do scaffold.

**RN-106 — Licença e crédito.** [Q 1.6, 1.10] O repositório base DEVE ter licença MIT. O README DEVE citar o Urdume e o Curso em Vídeo como inspiração. Nenhum texto, skill ou arquivo do Urdume PODE ser copiado.

**RN-107 — Fora da 1.0.** [Q 1.11] Ficam fora da versão 1.0: presets de código, Cursor e Gemini CLI, aprovação dupla, sincronização com GitHub Projects e etapa de design com Stitch e Nano Banana. O plugin do Claude Code saiu desta lista por decisão do dono em 18/12/2026 e entra na 1.0 (RN-909 a RN-912; plano em `_trama_dev/docs/plano-plugin.md`).
