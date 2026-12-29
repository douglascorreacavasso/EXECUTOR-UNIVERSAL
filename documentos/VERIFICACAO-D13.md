# Evidência D13 — EXECUTOR-UNIVERSAL

28/12/2026 — candidato Linux/POSIX.

87 testes locais, oito novos. Cinco testes de lote; três subprocessos encerrados abruptamente: criação completa recuperável, um byte parcial preservado, reversão após unlink reconciliada. Testes POSIX reais em raízes temporárias.

289 testes unitários e integrados aprovados (76 EXEGESE, 87 Executor, 126 ÍMPETO); 20 novos e 269 regressões. Três verificações D0 adicionais de formato. Laboratório Linux/POSIX, sem CI remota.

## Reprodução

Na pasta pai dos três repositórios:

```bash
for d in EXEGESE EXECUTOR-UNIVERSAL IMPETO; do
  (cd "$d" && PYTHONPATH="programa:../EXEGESE/programa:../EXECUTOR-UNIVERSAL/programa" python -m unittest discover -s testes -p 'test_*.py' && python testes/test_contratos.py) || exit 1
done
```

Ensaios de interrupção encerram subprocessos reais via os._exit com pontos de falha controlados em diretórios temporários; não equivalem a queda de energia. Testes de comparação unitários usam provas construídas; integração lê arquivos temporários reais. Windows nativo, BIM/CAIN real, serviço instalado e homologação não comprovados.

**Limites locais:** Rollback de grupo não é atômico; itens anteriores podem já ter sido removidos. Confirmação de parada externa e raiz privada exclusiva. Não protege de processo hostil do mesmo UID. Sem Windows nativo ou RPC de escrita.
