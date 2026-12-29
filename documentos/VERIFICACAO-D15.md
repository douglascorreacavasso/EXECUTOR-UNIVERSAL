# Evidência de regressão D15 — EXECUTOR-UNIVERSAL

28/12/2026 — candidato 0.1.0-d15.candidate.1, laboratório Linux/POSIX.

**94/94 testes aprovados (87 anteriores + 7 novos).** Na tríade, 311/311 (83 EXEGESE, 94 Executor, 134 ÍMPETO), incluindo 289 regressões e 22 testes D15. As três verificações D0 de formato também passaram. Ensaios novos executados na baseline antes das correções para demonstrar as lacunas.

## Casos novos

- `test_tampered_cache_lookup_and_replay_denied_without_observation`
- `test_corrupted_dependency_never_grants_dispatch`
- `test_rehashed_but_impossible_list_refused`
- `test_correlated_receipt_scope_rechecked`
- `test_impossible_fresh_adapter_evidence_not_success`
- `test_verified_original_replayed_without_new_read`
- `test_failing_receipt_replayed_without_new_read`

## Reprodução na pasta pai dos três repositórios

```bash
for d in EXEGESE EXECUTOR-UNIVERSAL IMPETO; do
  (cd "$d" && PYTHONPATH="programa:../EXEGESE/programa:../EXECUTOR-UNIVERSAL/programa" python -m unittest discover -s testes -p 'test_*.py' && python testes/test_contratos.py) || exit 1
done
```

Verificados hashes dos quatro schemas e do validador compartilhado conforme MANIFEST-D15. Todos os testes e exemplos anteriores, contratos anteriores e documentos D14 permanecem byte a byte iguais à baseline local. Word D15 aberto e renderizado em três páginas com diagrama incorporado; fontes DOT e Mermaid disponíveis. Maquetes D14 preservadas.

Testes usam arquivos e bancos temporários; provas divergentes e retornos de falha são simulados em casos direcionados. Sem migração de histórico, expansão de capacidades, CI remota comprovada, nova GUI, Windows nativo, integração BIM/CAIN real ou homologação. Hash de recibo não autentica origem.
