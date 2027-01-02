## 12. Avaliação

**RN-1001 — Testes ocultos.** Cada tarefa de avaliação DEVE ter testes que o agente não vê, rodados depois da implementação.

**RN-1002 — Benchmark.** [Q 9.1, 9.2, 9.3] O benchmark DEVE comparar a Trama com o mesmo briefing no Claude Code sem as skills, com um modelo leve e um forte, em três domínios, com `BENCHMARK_RUNS` execuções por combinação.

**RN-1003 — Métricas.** Cada execução DEVE registrar: testes ocultos aprovados (%), violações de contrato de camadas, achados de segurança, intervenções humanas, tokens, custo em dólar e minutos.

**RN-1004 — Meta do piloto.** [Q 9.4] No piloto de produto novo, pelo menos `PILOT_GREEN_TARGET` das tarefas DEVEM chegar verdes sem intervenção depois da aprovação do plano.

**RN-1005 — Resultado ruim também sai.** Execuções em que a Trama foi pior que a linha de base DEVEM aparecer no relatório publicado.
