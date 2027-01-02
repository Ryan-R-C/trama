## 11. Portabilidade, distribuição e servidor

**RN-901 — Pastas das skills.** [Q 2.8] As skills DEVEM existir uma vez, em `skills/` na raiz do repositório base, que é a pasta de skills do plugin (RN-909). O Claude Code as lê pelo plugin. Para o Codex e o Copilot, `trama sync` DEVE gerar `.agents/skills/` a partir dessa fonte. (Mudado em 18/12/2026: antes a fonte era `.agents/skills/`, com links em `.claude/skills/`.)

**RN-902 — Sincronização.** `trama sync` DEVE gerar `.agents/skills/` a partir de `skills/` do plugin, por link ou, onde links não funcionarem, por cópia. O CI DEVE recusar uma cópia diferente da fonte. (Mudado em 18/12/2026: antes o sync recriava os links de `.claude/skills/`.)

**RN-903 — Frontmatter.** As skills PODEM usar campos exclusivos do Claude Code. Se uma ferramenta recusar esses campos, `trama sync` DEVE gerar para a pasta dela cópias só com os seis campos do padrão Agent Skills.

**RN-904 — Produto novo.** [Q 2.6] `trama-init` DEVE perguntar o nome, criar o repositório público do app no GitHub, cloná-lo em `app/`, apagar `_trama_dev/` e zerar `.trama/board.json` e `.trama/approvals/`. Ela NÃO DEVE gerar código de app (RN-103).

**RN-905 — Atualização.** [Q 2.9] Skills, subagentes e hooks DEVEM ser atualizados pelo plugin (RN-909), e não copiados para o scaffold. `trama update --version <tag>` DEVE baixar só os templates e a configuração da tag do repositório base, mostrar o diff e aplicar só o que você confirmar. Arquivo editado localmente NÃO DEVE ser sobrescrito sem confirmação.

**RN-906 — GitHub Actions.** [Q 8.4, 8.5, 8.6] Uma issue do scaffold com o rótulo `trama:plan` DEVE disparar a especificação e o plano em PR de rascunho. O workflow DEVE limitar a execução a `MAX_TURNS_PLAN` turnos e cada tarefa de implementação a `MAX_TURNS_IMPLEMENT` turnos e `JOB_TIMEOUT_MIN` minutos.

**RN-907 — Runner próprio.** [Q 8.7] O runner DEVE usar o Agent SDK com `setting_sources` incluindo `"project"`, modo `dontAsk` e lista fechada de ferramentas; DEVE conferir que a skill existe na lista `slash_commands` da mensagem inicial antes de despachar `/skill`; DEVE parar em cada portão; e DEVE rodar cada job num contêiner sem root, com rede só para a API, o GitHub e o registro de pacotes.

**RN-908 — Segredos no servidor.** O ambiente de execução no servidor DEVE receber só a chave da API e um token de GitHub App de curta duração, restrito a contents, issues e pull requests dos dois repositórios do produto.

**RN-909 — Plugin do Claude Code.** [Decisão do dono, 18/12/2026] O repositório base DEVE ser também um plugin e um marketplace do Claude Code: `.claude-plugin/plugin.json` com `name: "trama-agent"` e a mesma versão do pacote em `tools/trama/`, e `.claude-plugin/marketplace.json`, de nome `trama`, publicando o plugin em `"./"`. Skills ficam em `skills/<nome>/`, subagentes em `agents/` e hooks em `hooks/hooks.json`. As pastas das skills usam o nome final em inglês sem o prefixo `trama-`, porque o Claude Code já mostra `trama-agent:<nome>`. A skill `trama-agente` entra no plugin como `skills/agent/` (decisão do dono, 18/12/2026). Um dev DEVE conseguir instalar tudo com `/plugin marketplace add` e `/plugin install`, e um scaffold DEVE declarar o plugin em `extraKnownMarketplaces` e `enabledPlugins` do `.claude/settings.json`. A versão DEVE subir a cada mudança no plugin, porque o Claude Code guarda o plugin em cache pela versão e só atualiza um plugin instalado quando ela muda. Com `"source": "./"`, o marketplace segue o ref de onde foi adicionado; para fixar uma tag, a entrada DEVE usar uma fonte git com `ref`, ou o fixo fica num marketplace separado.

**RN-910 — Skill de entrada.** [Decisão do dono, 18/12/2026] O plugin DEVE ter a skill `using-trama`, que não faz trabalho: ela lê o estado nos arquivos (briefing, spec, plano, aprovações, quadro) e chama a skill da etapa seguinte, por uma tabela de roteamento escrita na própria skill. Ela NÃO DEVE chamar `approve`, `publish` nem `guided-test`; nesses portões DEVE dizer ao humano o comando exato a digitar, que no portão de aprovação é o comando de terminal da RN-503 (RN-509, RN-609). Enquanto a skill `publish` não existir, depois de uma revisão aprovada a `using-trama` DEVE dizer que a tarefa está pronta para publicar e abrir o PR só quando o humano pedir. Só `using-trama` e `orchestrate` PODEM chamar outra skill. Se o dev pedir para não usar a Trama numa tarefa, a skill obedece, e os hooks continuam valendo.

**RN-911 — Início de sessão.** Um hook `SessionStart` do plugin, com matcher `startup|clear|compact`, DEVE achar a pasta do projeto: a pasta da sessão ou a ancestral mais próxima que tenha `.trama/`. Então:

- na raiz de um projeto Trama, DEVE injetar o texto de `using-trama`;
- numa subpasta de um projeto Trama, como `app/`, DEVE injetar uma linha pedindo para abrir a sessão na raiz;
- no repositório base, reconhecido por `_trama_dev/`, NÃO DEVE rotear pela `using-trama`, porque a spec de produto não fica na raiz do template (RN-206); DEVE injetar uma linha que manda seguir `_trama_dev/CLAUDE.md`;
- fora de qualquer projeto Trama, DEVE injetar uma linha só, dizendo como começar um, com `/trama-agent:init` ou `/trama-agent:adopt` quando essas skills existirem;
- se não conseguir ler `using-trama`, DEVE dizer isso e mandar carregá-la pelo Skill tool, sem afirmar que a pasta não é um projeto Trama.

O hook DEVE usar só a biblioteca padrão (RN-701) e rodar com `python3`, caindo para `python` e `py -3` quando ele falta, para funcionar no Git Bash do Windows. Os guardas do plugin DEVEM usar a mesma pasta do projeto: saem com 0 sem agir só fora de qualquer projeto Trama, e dentro dele continuam falhando fechado (RN-706).

**RN-912 — CLI instalado.** Fora do repositório base, as skills DEVEM chamar o CLI como `trama …`, instalado por `uv tool install` a partir da tag do repositório base. O hook `SessionStart` DEVE conferir se `trama --version` é igual à versão do plugin e, se não for, dizer o comando que corrige.
