# Evidência de verificação D11 — EXECUTOR-UNIVERSAL

28/12/2026 · candidato Linux/POSIX.

69 testes locais, nove novos em diretórios temporários POSIX reais. Criação, repetição, rollback, pré-existência, symlink/hardlink, alteração de conteúdo, substituição, vínculo da raiz e falha de escrita verificados.

246 testes unitários e de integração aprovados (64 EXEGESE, 69 Executor, 113 ÍMPETO); 24 novos e 222 regressões. Três verificações D0 adicionais de formato (3 schemas, 3 fixtures, 7 negativos, 3 hashes e correlação de IDs por repositório). Laboratório Linux/POSIX; sem CI remota.

## Reprodução local

Na pasta pai contendo os três repositórios (nomes IMPETO, EXEGESE e EXECUTOR-UNIVERSAL):

```bash
for d in EXEGESE EXECUTOR-UNIVERSAL IMPETO; do
  (cd "$d" && PYTHONPATH="programa:../EXEGESE/programa:../EXECUTOR-UNIVERSAL/programa" python -m unittest discover -s testes -p 'test_*.py' && python testes/test_contratos.py) || exit 1
done
```

Nomes de arquivos e dados de teste são sintéticos; operações reais somente em diretórios temporários. Comparação de evento e execução manual é ensaio pequeno com orçamento pareado, não benchmark.

**Não comprovado:** API local opt-in, fora do catálogo e de receipts RPC. Não há proteção contra processo hostil com mesmo UID; verificação/unlink não atômicos. Sem Windows nativo ou escrita em arquivos pessoais. BIM/CAIN reais, instalação física, homologação e CI remota pendentes.
