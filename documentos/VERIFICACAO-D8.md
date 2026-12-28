# Verificação D8 — Executor Universal

28/12/2026. Linux x86_64, Python 3.12.16, arquivos temporários e workers locais.

| Suíte | D7 | Novos | Aprovados |
|---|---:|---:|---:|
| EXEGESE | 40 | 6 | 46 |
| Executor | 41 | 6 | 47 |
| Integração ÍMPETO | 80 | 8 | 88 |
| Total | 161 | 20 | 181 |

47 testes próprios, 6 novos. Métricas reais Unicode/CRLF, buffer vazio, NUL, inválido, tamanho excessivo, symlink e traversal; replay idempotente; núcleo reproduz métricas anteriores. Preflight recusa DOS, caminhos e colisões case-insensitive; nenhum acesso a Windows.

Três regressões D0 separadas: cada 3 schemas, 3 fixtures, 7 negativos, hashes e correlação. Contratos D0 e wire D4 inalterados.

## Reprodução

```bash
export PYTHONPATH="$PWD/IMPETO/programa:$PWD/EXEGESE/programa:$PWD/EXECUTOR-UNIVERSAL/programa"
for d in EXEGESE EXECUTOR-UNIVERSAL IMPETO; do
  python -m unittest discover -s "$d/testes" -q || exit
  python "$d/testes/test_contratos.py" || exit
done
```

Diretório pai dos três clones (local ÍMPETO como IMPETO). Falha de reserva simulada por exceção local antes do despacho; não teste de desligamento físico. A reordenação D8 usa fornecedor determinístico de envelope; não CAIN/Ollama real. Preflight Windows sintático, não I/O nativo. Sem instalação PC físico, homologação Windows, BIM real, CI remoto ou benchmark geral. Candidato sem merge.
