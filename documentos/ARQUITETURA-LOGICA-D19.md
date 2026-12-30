# Executor Universal — coerência de prova D19

**0.1.0-d19.candidate.1**. Suplemento D14–D18.

O adaptador deve proteger o journal e a telemetria contra provas contraditórias. Um relógio civil que retrocede, uma prova negativa com hash positivo ou uma amostra indeterminada não pode confirmar execução nem alimentar ranking.

## Invariantes

| Regra | Decisão |
|---|---|
| Cronologia | Início ≤ fim em instantes com fuso; frações decimais além dos microssegundos comparadas sem arredondar. Horários iguais são válidos. |
| Prova positiva | Identidade, digest, verificador, estado e evidência física coerentes (D15), além da cronologia. |
| Sem prova | No perfil de laboratório, efeito none ou unknown, evidência ausente, nenhum hash/check e verificação não passed. Não equivale a sucesso nem a certeza sobre efeito desconhecido. |
| Novo recibo | Validar correlação e cronologia antes de INSERT. Se relógio civil regrediu, ValueError e rollback; cliente não recebe uma falsa confirmação. O prazo da observação continua monotônico. |
| Recuperação | Recibo guardado com ordem invertida não é retornado em lookup/replay; não executar para reparar a prova. Predecessor incoerente não libera dependente. |
| Telemetria | Amostra positiva exige verified_observation; negativa somente failed / none sem evidência, hash ou checks. Unknown/uncertain ou evidência impossível não é observação de falha ou êxito. |

## Fluxo

```mermaid
flowchart TB
  a["Observação concluída / recibo<br/>guardado ou predecessor"]
  b{"Prova coerente no perfil<br/>(inclusive cronologia)?"}
  c["Recusar confirmação;<br/>sem INSERT ou replay"]
  d["Persistir/retornar recibo<br/>ou liberar dependência válida"]
  e{"Telemetria opt-in?"}
  f{"Amostra positiva verificada<br/>ou falha conhecida sem prova?"}
  g["Registrar amostra idempotente"]
  h["Não registrar amostra"]
  a --> b
  b -->|não| c
  b -->|sim| d
  d -->|execute / lookup| e
  e -->|sim| f
  e -->|não| h
  f -->|sim| g
  f -->|não| h
```

## Telas D14
Ambiente e capacidades e Recibos D14: apresentar resultado incoerente como não confirmável. Ranking de adaptadores não usa amostra indevida. Sem nova tela.

## Limites
Rollback não implica ausência de observação física: adaptador é read-only. A cronologia civil não autentica tempo, não substitui timeout monotônico nem corrige registros anteriores. Windows/BIM/CAIN não homologados.

## Código
core.py: execute, _saved_outcome, _dependencies; experience.py: _observe; proof.py; testes/test_executor_d19.py.

[Word com desenho](ARQUITETURA-D19.docx) · [Maquetes D14](ARQUITETURA-D14.docx) · [Verificação](VERIFICACAO-D19.md)
