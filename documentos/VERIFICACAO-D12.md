# Evidência de verificação D12 — EXECUTOR-UNIVERSAL

28/12/2026 · candidato Linux/POSIX.

79 testes locais, dez novos: oito de reconciliação POSIX e dois gates da bancada Windows. Falhas reais injetadas em escrita, fsync e unlink; identidade desconhecida, parcial ou substituída não foi adotada. O ensaio Windows recusou execução no Linux.

269 testes unitários e de integração aprovados (70 EXEGESE, 79 Executor, 120 ÍMPETO); 23 novos e 246 regressões. Três verificações D0 adicionais de formato. Laboratório Linux/POSIX, sem CI remota.

## Reprodução local

Na pasta pai contendo os três repositórios (nomes IMPETO, EXEGESE e EXECUTOR-UNIVERSAL):

```bash
for d in EXEGESE EXECUTOR-UNIVERSAL IMPETO; do
  (cd "$d" && PYTHONPATH="programa:../EXEGESE/programa:../EXECUTOR-UNIVERSAL/programa" python -m unittest discover -s testes -p 'test_*.py' && python testes/test_contratos.py) || exit 1
done
```

Nomes de arquivos e dados de teste são sintéticos; operações reais somente em diretórios temporários. Bancada D12 local com relógio: service=finished, polls=1, portfolio=completed, reserved_steps=1. Falhas de I/O foram injetadas em sandbox temporária. Windows no Linux retornou executed=false; não houve ensaio Windows nativo.

**Não comprovado:** Não repara conteúdo parcial, não escreve ou remove na reconciliação e não prova autoria de remoção por ausência. Confirmação externa de parada, raiz exclusiva; Windows nativo e RPC de escrita pendentes. BIM/CAIN reais, instalação física, homologação e CI remota pendentes.
