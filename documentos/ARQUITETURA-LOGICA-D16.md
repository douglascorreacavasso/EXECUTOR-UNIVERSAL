# Executor Universal — revisão lógica D16

**0.1.0-d16.candidate.1** — complemento D14/D15.

A política local estrita precisa recusar critérios incompatíveis mesmo quando a missão chega diretamente ao adaptador. D16 mantém a autorização independente do ÍMPETO e do EXEGESE.

## Invariantes

| Regra | Decisão |
|---|---|
| Tamanho exato × limite | a.txt exige 9 bytes e no máximo 8. Incompatível. Dois tamanhos exatos diferentes também são incompatíveis. |
| Digest exato | Dois SHA-256 iguais a valores diferentes no mesmo caminho não descrevem um objetivo conjunto. |
| Mínimo de bytes | 3 ocorrências de “é” precisam de pelo menos 6 bytes UTF-8; não cabem em 5. Contagens de linhas e palavras dão limites inferiores conservadores. |
| Compatibilidade | 5 bytes e no máximo 5 são compatíveis. Caminhos distintos são independentes. IDs, ordem, critérios e capacidades continuam intactos. |
| Política estrita | StaticGrants confere contrato, tipos, efeito, orçamento e capacidade; aplica a mesma checagem de coerência antes de abrir raiz ou banco no Executor. |
| Recusa | PermissionError com índices contraditórios. Nenhuma ação, recibo ou banco novo para a missão recusada. |
| Política válida | Conservar todas as validações anteriores de comando, escopo, dependências, prova, idempotência e critério. |

## Fluxo

```mermaid
flowchart TB
  a["Política estática local"]
  b{"Slots, efeitos e<br/>capacidades válidos?"}
  c{"Contradição necessária<br/>no mesmo caminho?"}
  d["Recusar política<br/>sem abrir banco"]
  e["Abrir raiz e banco<br/>validar comandos"]
  a --> b
  b -->|não| d
  b -->|sim| c
  c -->|sim| d
  c -->|não| e
```

## Telas D14
Ambiente e capacidades D14 expõe recusa da política local; Recibos e recuperação não mostra recibo inventado para missão sem execução. Nenhuma tela nova.

## Limites
Somente o perfil opt-in StaticGrants (strict_static=True) recebe essa regra; perfil normal continua validando capacidades e provas de operação. Hash não autentica identidade física; não há snapshot transacional entre arquivos. Sem mudança de adaptadores, catálogo, escrita ou Windows.

## Código
static_grants.py: StaticGrants.__init__; goal_logic.py; testes/test_executor_d16.py

[Word com desenhos](ARQUITETURA-D16.docx) · [Arquitetura e maquetes D14](ARQUITETURA-D14.docx) · [Verificação](VERIFICACAO-D16.md)
