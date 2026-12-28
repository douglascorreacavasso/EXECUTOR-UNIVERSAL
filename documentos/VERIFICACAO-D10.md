# Verificação D10 — EXECUTOR-UNIVERSAL

28/12/2026; versão 0.1.0-d10.candidate.1. Linux/Python 3.12.16, arquivos temporários e bancos independentes. Não é homologação física.

## Resultados

60 testes próprios, sete novos. POSIX real em temporários: hash/tamanho estritos, idempotência e catálogo mínimo; path, tarefa, capacidade e escopo divergentes recusados antes de recibos. Digest/tamanho incompatíveis retornam falha, sem evidência de sucesso; binding impede alterar perfil no mesmo DB. Critério dinâmico recusado. Sonda Windows em double: autorização de tarefa/caminho, duas observações e resultado de critério, sem recibo; recusa dependências sem prova. Nenhuma chamada Windows real.

Total conjunto: **222/222** testes (58 EXEGESE, 60 Executor, 104 integração; 21 novos), três regressões D0 de formato. Workers locais reais; sonda Windows usa double, não efeito nativo.

## Reprodução

Na pasta do repositório (três candidatos irmãos para integração):

```bash
PYTHONPATH=programa python -m unittest discover -s testes -p 'test_*.py'
python testes/test_contratos.py
```

## Limites

Estimativa de duração de recibo, não latência fim a fim. Comparação simples, não benchmark geral. Sem daemon, cancelamento instantâneo, modelo neural, adaptador Windows homologado, CAIN/Ollama real, BIM, CI remota, instalação física, escrita nos alvos ou merge. [Perfil D10](../contratos/PERFIL-D10.md).

Próximo: D11: executar os ensaios Windows D9/D10 em laboratório autorizado, validar identidade de raiz e concorrência reais, recibos e dependências; avaliar efeitos reversíveis em sandbox separada sem promover automaticamente.
