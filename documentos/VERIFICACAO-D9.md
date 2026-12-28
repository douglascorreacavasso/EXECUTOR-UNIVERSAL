# Verificação D9 — EXECUTOR-UNIVERSAL

Data: 28/12/2026; versão 0.1.0-d9.candidate.1. Linux/Python 3.12.16, arquivos temporários e bancos independentes. Não é homologação física.

## Resultado

53 testes próprios, 6 novos. Double de API: duas aberturas e fechamentos, leituras e métricas; recusa raiz divergente/reparse, filho reparse, múltiplos links, volume distinto, tamanho excessivo, alteração de metadados entre observações, mudança de identidade, nomes inseguros. NativeWindows recusa Linux; catálogo Windows não habilitado. Nenhum teste chamou a API Windows real.

Total conjunto: **201/201** (52 EXEGESE, 53 Executor, 96 integração; 20 novos), três regressões D0 de formato. A execução integrada usa os três candidatos irmãos e workers locais; nenhum CAIN/BIM real. Testes de API Windows usam double, não efeito nativo.

## Reprodução

Na pasta do repositório (os três repos candidatos devem estar lado a lado para integração):

```bash
PYTHONPATH=programa python -m unittest discover -s testes -p 'test_*.py'
python testes/test_contratos.py
```

## Limitações e promoção

Não há daemon de supervisão, cancelamento instantâneo de I/O, previsão de duração aprendida, adaptador Windows homologado, CAIN/Ollama real, BIM, CI remoto ou instalação física. Sem alteração contratual D0/D4, escrita em alvos ou merge. [Perfil D9](../contratos/PERFIL-D9.md).

Próximo: D10: executar ensaio nativo em Windows autorizado, revisar assinatura ABI/handling de erros e identidade do volume, concorrência e reparse na raiz/ancestrais; implementar binding de raiz, autorização por missão, recibos e integração do catálogo apenas após gate.
