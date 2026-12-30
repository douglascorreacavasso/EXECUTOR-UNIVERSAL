# Executor Universal — consistência D18

**0.1.0-d18.candidate.1**. Suplemento D14–D17.

Não localizar uma chave de idempotência não prova que a tarefa não tem recibo. A D18 confere a identidade persistida antes de informar ausência ou usar a prova.

## Invariantes

| Regra | Decisão |
|---|---|
| Lookup | Validar comando e política. Ler chave, identidade de tarefa e dependências no mesmo snapshot. None somente se chave e tarefa não possuem recibo. |
| Chave alternativa | Se tarefa já tem recibo sob outra chave ou existem múltiplos recibos para ela, ValueError (RPC invalid); nenhum dado de erro nem execução. |
| Recibo existente | Recibo único ainda exige correlação, digest do comando e prova D15, além de dependências e critério estrito quando aplicável. Replay de tarefa com múltiplos recibos é recusado. |
| Predecessor | Múltiplos recibos válidos e correlacionados para um predecessor impedem escolher arbitrariamente qual prova habilita o dependente; PermissionError. Base não é reparada nem apagada. |

## Fluxo

```mermaid
flowchart TB
  a["Lookup autorizado<br/>(snapshot SQLite)"]
  b{"Mais de um recibo da tarefa<br/>ou outra chave existente?"}
  c["Recusar identidade divergente<br/>RPC invalid"]
  d{"Chave encontrada?"}
  e["None: ausência confirmada"]
  f["Validar recibo e dependências<br/>sem executar"]
  g["Prova única ou erro"]
  a --> b
  b -->|sim| c
  b -->|não| d
  d -->|não| e
  d -->|sim| f
  f --> g
```

## Telas D14
Recibos e recuperação D14: ausência real separada de identidade divergente. A Mesa de execução não apresenta recibo ambíguo como confirmação. Nenhuma tela nova.

## Limites
Teste de duplicidade injeta duas linhas reais de bancos isolados para simular histórico inconsistente; a operação normal já impede duplicidade. Não há correção de bancos, autenticação criptográfica, novo adaptador, efeito escrito ou homologação Windows.

## Código
core.py: lookup, execute, _dependencies; testes/test_executor_d18.py

[Word com desenhos](ARQUITETURA-D18.docx) · [Maquetes D14](ARQUITETURA-D14.docx) · [Verificação](VERIFICACAO-D18.md)
