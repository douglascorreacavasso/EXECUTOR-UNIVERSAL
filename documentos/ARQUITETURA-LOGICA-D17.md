# Executor Universal — continuidade D17

**0.1.0-d17.candidate.1** — suplemento D14–D16.

Quando lookup ou execute não conseguem acessar a infraestrutura local, o worker não deve informar que o comando foi proibido nem retornar ausência de recibo. A confirmação permanece vinculada ao journal.

## Regras

| Regra | Decisão |
|---|---|
| unavailable | Falha de infraestrutura ou processo. Não significa que a política recusou ou que houve ausência de efeito. Envelope sem dados; cliente mapeia para ConnectionError. |
| denied | Recusa explícita da política local, PermissionError sem errno do SO. Não concede nova autoridade nem comprova o que aconteceu em tentativa anterior. |
| invalid / clarify | Comando inválido ou instrução ambígua. Não emitir ação válida por aproximação; D16 mantém diagnóstico e prévia. |
| ok | Dados correlacionados ao envelope; recibo e evidência ainda sujeitos aos validadores D15. Lookup com entry=null é diferente de indisponibilidade. |
| Infraestrutura | PermissionError com errno do SO que escapa da operação vira unavailable (sem dados). Ex.: acesso à raiz ou abertura de recurso; não comprova ausência de ação. |
| Política | PermissionError explícito sem errno vira denied. Validações de escopo, capacidade, dependências, critério e integridade D15/D16 não mudam. |
| Lookup | Somente consulta válida ao journal que não encontra chave devolve ok com entry=null. Recibo íntegro retorna a mesma prova. Erro de consulta não autoriza novo despacho. |
| Falha de observação | O adaptador continua persistindo recibo failed quando a observação não pode ser comprovada. Não converter esse recibo em erro RPC temporário. |

## Fluxo

```mermaid
flowchart TB
  a["Envelope correlacionado<br/>+ configuração local"]
  b{"Política e operação<br/>permitidas?"}
  c{"Trabalhador / recurso<br/>disponível?"}
  d["Resposta denied<br/>sem dados"]
  e["Resposta unavailable<br/>sem dados"]
  f["Executar / consultar journal<br/>com identidade original"]
  g["Resposta ok correlacionada<br/>ou erro de contrato"]
  a --> b
  b -->|não| d
  b -->|sim| c
  c -->|não| e
  c -->|sim| f
  f --> g
```

## Telas D14
Ambiente e capacidades D14 distingue trabalhador indisponível de negação da política; Recibos e recuperação mantém ausência de confirmação separada de ausência de registro. Nenhuma tela nova.

## Limites
Classificação baseada na exceção do SO que escapa do adaptador, não em garantia de recuperação. Não autoriza acesso alternativo, nova raiz, replay irrestrito ou efeitos escritos. Perfil POSIX de laboratório e StaticGrants opt-in mantidos; Windows e integração externa não homologados.

## Código
worker.py: handle; core.py: lookup/execute e validação D15 preservados; testes/test_executor_d17.py

[Word com desenhos](ARQUITETURA-D17.docx) · [Maquetes e arquitetura D14](ARQUITETURA-D14.docx) · [Verificação](VERIFICACAO-D17.md)
