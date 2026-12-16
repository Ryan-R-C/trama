---
name: trama-projetos
description: Gerenciar agrupamento de chats em projetos, atribuir não categorizados ao Geral.
disable-model-invocation: true
argument-hint: "[list|create|assign|files|scan|scan-files|export|generalize]"
allowed-tools: Bash(uv run trama project *)
---

`uv run trama project $ARGUMENTS`

Gerencia projetos de agrupamento de chats. Chats sem assunto são atribuídos ao projeto "Geral" (General).

## Comandos:
- `uv run trama project list` - Mostrar todos os projetos e seus chats
- `uv run trama project create <name>` - Criar um novo projeto
- `uv run trama project assign <chat_id> <project>` - Atribuir chat a projeto
- `uv run trama project files <project>` - Listar arquivos no projeto
- `uv run trama project scan` - Escanear perfis Hermes por chats e particionar por assunto
- `uv run trama project scan-files` - Escanear diretórios de projetos e transcrições de chat
- `uv run trama project export` - Exportar transcrições de chat para arquivos JSON no cache Hermes
- `uv run trama project generalize` - Mover todos os chats sem assunto para Geral

## Como funciona:
1. **Scan**: O comando `scan` lê os chats diretos dos perfis Hermes (`state.db`) usando a tabela `messages`
2. **Export**: O comando `export` cria arquivos JSON de transcrição em `AppData/Local/hermes/cache/chat_transcripts`
3. **Particionamento**: Cada chat é classificado pelo primeiro erro do usuário para extrair o assunto
4. **Geral**: Chats sem assunto identificável vão para o projeto "Geral"
5. **Arquivos**: O comando `scan-files` procura por arquivos em diretórios de projeto e transcrições exportadas

## Estrutura de Arquivos:
- `.trama/projects/projects.json` - Armazena a lista de projetos com chats e arquivos associados
- `AppData/Local/hermes/cache/chat_transcripts/` - Diretório de transcrições exportadas
- `AppData/Local/hermes/profiles/<profile>/state.db` - Banco de dados principal do Hermes

## Exemplo de Uso:
```bash
# Escanear e particionar chats
uv run trama project scan

# Exportar transcrições
uv run trama project export

# Ver arquivos de um projeto
uv run trama project files "Nome do Projeto"

# Listar todos os projetos
uv run trama project list
```