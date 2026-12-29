# Executor Universal — revisão lógica D15

**0.1.0-d15.candidate.1**. Suplemento de D14, não expansão funcional.

A idempotência já persistia resultados, mas replay e lookup retornavam o conteúdo salvo sem recomputar a prova completa; dependências aceitavam recibo de sucesso sem conferir seu hash. D15 revalida observação nova e recibo anterior, sem repetir execução para reparar um registro divergente.

## Decisão

| Condição | Decisão |
|---|---|
| Autorização permanece | Validar comando e política local antes de ler recibos ou fazer observações. Não modificar catálogo, capacidades, raiz ou grants. |
| Cache / lookup | Chave existente exige digest da requisição igual, ID de recibo, escopo, missão, tarefa e verificador correlacionados. |
| Sucesso salvo | Recomputar hash, checagens e semântica de evidência com inputs reais; no perfil estrito revalidar critério. Retornar original se válido. |
| Falha salva | Recibo failed, effect_status none, sem evidência ou verificação passada pode ser devolvida sem nova observação. |
| Dependência | Recibo local: schema, escopo, missão, chave, digest, verificador, sucesso e evidência coerentes. Sem prova válida, PermissionError antes de I/O. |
| Observação nova | Duas leituras iguais e semanticamente válidas, dentro do prazo; prova incoerente gera falha, não sucesso. Retorno tem cópia do escopo, não altera o comando do chamador. |

## Fluxograma

```mermaid
flowchart TB
  a["Contrato + política local"]
  b["Chave existente?"]
  c["Revalidar identidade,<br/>recibo e evidência"]
  d["Recibo e predecessores<br/>válidos?"]
  e["Predecessores<br/>com prova válida?"]
  f["Observar duas vezes"]
  g["Observação coerente<br/>e verificada?"]
  h["Recibo salvo,<br/>sem nova leitura"]
  i["Recusar; não reparar<br/>por repetição"]
  j["Persistir recibo<br/>de sucesso ou falha"]
  k["Lookup: None"]
  a --> b
  b -->|sim| c
  c --> d
  d -->|sim| h
  d -->|não| i
  b -->|execute novo| e
  b -->|lookup sem chave| k
  e -->|sim| f
  e -->|não| i
  f --> g
  g -->|sim / não| j
```

## Casos

| Caso | Resultado |
|---|---|
| Cache divergente | Recebimento já está salvo, mas entries foi alterado sem atualizar hash. Lookup/replay recusam. Nenhuma nova I/O nem novo recibo. |
| Rehash impossível | Lista contém a.txt duas vezes e hash recalculado. A semântica mínima recusa mesmo com hash autoconsistente. |
| Predecessor corrompido | A tarefa dependente de listagem nunca chega ao adaptador se sua prova persistida diverge. |
| Recibo íntegro | Repetir contrato autorizado retorna recibo e evidência idênticos sem chamar _observe. Falha registrada também é idempotente. |

## Telas D14
Ambiente e capacidades permanece igual. Execuções e sandbox mantém estado das dependências. Recibos e recuperação apresenta motivo da recusa de lookup/replay e não oferece reparar por execução automática. Sandbox local separado não foi alterado.

## Limites
Predecessores históricos guardam digest da requisição, não seus inputs completos; verificamos schema, vínculo, política de capacidade, hash e forma/limites da evidência, mas não reconstruímos o comando nem o literal original. Hash não autentica banco hostil, que continua fora do modelo de confiança. Sem mudança do sandbox, Windows nativo, nem nova escrita.

## Código
core.py: _saved_outcome, _dependencies, lookup, execute; proof.py; testes/test_executor_d15.py

[Word com desenho](ARQUITETURA-D15.docx) · [Arquitetura e maquetes D14](ARQUITETURA-D14.docx) · [Evidência D15](VERIFICACAO-D15.md)
