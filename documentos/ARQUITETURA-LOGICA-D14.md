# EXECUTOR UNIVERSAL — arquitetura lógica D14

**D14-design.1, 28/12/2026** — projeto documental. Runtime preservado: `0.1.0-d13.candidate.1`.

[Documento Word com diagramas e telas](ARQUITETURA-D14.docx) | [Telas](TELAS-D14.md)

## Papel e limites
Executor Universal é o mecanismo que transforma um contrato de ação tipado em efeito observado e recibo. Adaptar-se a um sistema operacional significa selecionar um adaptador comprovado para aquela capacidade, não gerar comandos arbitrários ou presumir acesso a todos os sistemas.
| Elemento | Regra de funcionamento |
|---|---|
| Entrada | Comando canônico, missão autorizada localmente, raiz física, catálogo, limites e dependências. |
| Saída | Recibo correlacionado, efeito observado, verificações e evidência; bloqueio ou incerteza se não houver suporte confiável. |
| Estado D13 | Adaptador POSIX de laboratório, sete capacidades read-only; sandbox local de criação de texto separado; sonda Windows isolada, não homologada em Windows. |
| Arquitetura-alvo (proposta) | Porta capability → adaptador compatível por plataforma, política, tipo e versão; execução e verificação independentes da escolha. Sem modelo obrigatório. |
Não usar LLM como executor soberano. Um modelo leve pode propor rota ou adaptação futura; o executor real é o núcleo determinístico com adaptadores e validação.
```mermaid
flowchart TB
  a["Comando tipado"]
  b["Política local + catálogo"]
  c["Motor de despacho<br/>identidade / pré-condições"]
  d["Adaptador compatível<br/>POSIX / outros sob validação"]
  e["Observação / verificação"]
  f["Recibo + journal local"]
  g["Sandbox separado<br/>autorização específica"]
  a --> b
  b --> c
  c --> d
  d --> e
  e --> f
  f -->|lookup| c
  g -->|prova local| e
```
[Fonte DOT](diagramas/D14-logica-01.dot)
## Integração lógica da tríade
O Executor recebe o que deve fazer, não decide o objetivo. A autorização vem da configuração operacional confiável local, e não de uma frase ou de um identificador recebido como texto.
| Elemento | Regra de funcionamento |
|---|---|
| Objetivo e missão | BIM, pessoa ou Gerente origina a necessidade; ÍMPETO registra critérios, escopo, orçamento, autorização e dependências. Não confundir objetivo com comando. |
| Tarefa e contrato | ÍMPETO solicita tradução; EXEGESE entrega comando tipado ou diagnóstico. ÍMPETO confere correspondência com seu plano; só então envia ao Executor. |
| Efeito e evidência | Executor verifica autoridade local, executa e retorna recibo associado ao comando; ÍMPETO compara o recibo e a evidência com o critério final. |
| CAIN e modelos locais | Alternativas ou candidatos são sugestões. Sem ampliar lista, escopo, efeito, permissões ou orçamento. Não existe dependência obrigatória de modelo local neste candidato. |
| Persistência | Memórias e bancos separados por função e escopo. Identificadores e hashes correlacionam missão, tarefa, comando e recibo; reinício reconstitui a partir do journal, não do discurso. |
D13: integração por processos locais e envelopes JSON; laboratório Linux/POSIX. BIM, Gerente e CAIN real não homologados. O desenho conceitual não representa conexões externas ativas.
A seta EXEGESE → Executor representa a passagem lógica do comando validado por ÍMPETO, não uma conexão de execução direta entre os dois workers.
```mermaid
flowchart TB
  a["BIM / pessoa / Gerente<br/>Objetivo + autorização"]
  b["ÍMPETO<br/>Missão, DAG, próxima ação"]
  c["EXEGESE<br/>Comando tipado ou dúvida"]
  d["Executor Universal<br/>Política, adaptador, execução"]
  e["Recibo + evidência<br/>correlacionados"]
  f["ÍMPETO<br/>Critério, progresso, próxima ação"]
  g["CAIN<br/>Alternativas — sem autoridade"]
  a -->|objetivo| b
  b -->|tarefa| c
  c -->|contrato via ÍMPETO| d
  c -->|dúvida| b
  d -->|prova| e
  e -->|verificar| f
  f -->|continuar se necessário| b
  g -->|sugestão| b
```
[Fonte DOT](diagramas/D14-logica-02.dot)
## Algoritmo de despacho e prova
D13 vincula banco à missão e raiz física por digest e identidade do diretório aberto. A capacidade disponível depende do perfil POSIX, do catálogo e da política local.
| Elemento | Regra de funcionamento |
|---|---|
| 1. Validar | Schema, mission_id/scope, capacidade, versão 1.0.0, efeitos, timeout, campos exatos, pre/post/verifier e grants estáticos quando habilitados. |
| 2. Dependências | Recibos locais dos predecessores; para descoberta, comprovar lista e inclusão do candidato. Não confiar apenas em IDs apresentados. |
| 3. Identidade | Consultar chave por escopo/missão/idempotência; comando igual → devolver recibo anterior; hash diferente ou tarefa reutilizada com chave distinta → recusar. |
| 4. Realizar | Prazo e orçamento de tarefa; operações por descritor de raiz, nomes simples, nofollow, arquivo regular de um link ≤ 1 MiB. Sem shell. |
| 5. Verificar | Duas observações compatíveis e comparação de evidência; persistir recibo. lookup não cria trabalho. ÍMPETO verifica critério final separadamente. |
Rastreio: programa/executor_universal/core.py (platform_profile, _check, _dependencies, _observe, execute, lookup), static_grants.py, text_metrics.py.
```mermaid
flowchart TB
  a["Comando + política local"]
  b["Schema / escopo / dependências OK?"]
  c["Chave já registrada?"]
  d["Mesmo comando?"]
  e["Executar adaptador POSIX"]
  f["Observações compatíveis?"]
  g["Recibo verificável"]
  h["Recusar / incerto"]
  i["Devolver recibo salvo"]
  a --> b
  b -->|sim| c
  b -->|não| h
  c -->|sim| d
  c -->|não| e
  d -->|sim| i
  d -->|não| h
  e --> f
  f -->|sim| g
  f -->|não| h
```
[Fonte DOT](diagramas/D14-logica-03.dot)
## Estados, idempotência e recuperação
O recibo deve distinguir se uma operação foi autorizada, se aconteceu e se pôde ser verificada. O estado da operação não equivale à decisão final da missão.
| Elemento | Regra de funcionamento |
|---|---|
| Antes de efeito | Entrada ou dependência inválida, plataforma incompatível ou política não permite: recusar/bloquear; não executar. |
| Efeito verificado | Resultado correlacionado ao comando e prova validada. Same key + same request retorna recibo original; colisão é recusada. |
| Falha / incerteza | Não houve prova suficiente ou observações divergiram: resultado não verificado. Não inventar prova nem repetir automaticamente efeito de escrita desconhecido. |
| Sandbox isolado D13 | sandbox.text.create local, máximo 16 tarefas e 64 KiB de texto por limite definido; estados prepared, created, rollback_pending, rolled_back, uncertain, abandoned, blocked. |
| Reconciliar | Se houve interrupção do sandbox, só reconciliar após confirmação de proprietário parado e inspeção. Preflight de grupo não é transação atômica; rollback explícito e com hashes. |
| Alvo | Adaptadores com contrato de prova e de reversibilidade; distinguir operação reversível/irreversível, ausência de prova e compensação autorizada. |
Diagrama: sandbox local, não fluxo RPC integrado. Rastreio: sandbox_artifacts.py e SANDBOX-D13.md; core.py para read-only.
```mermaid
flowchart TB
  a["prepared"]
  b["created"]
  c["rollback_pending"]
  d["rolled_back"]
  e["uncertain"]
  f["blocked / abandoned"]
  a -->|prova criação| b
  a -->|interrupção| e
  b -->|rollback aprovado| c
  c -->|prova| d
  c -->|interrupção| e
  e -->|reconciliar criação| b
  e -->|reconciliar rollback| d
  e -->|conflito / abandono| f
```
[Fonte DOT](diagramas/D14-logica-04.dot)
## Adaptação por capacidade e experiência
A identidade da tarefa e o contrato não deveriam mudar apenas porque o computador usa outro sistema. A implementação por plataforma muda; os requisitos de resultado, autoridade e verificação permanecem.
| Elemento | Regra de funcionamento |
|---|---|
| Catálogo D13 | files.list, files.sha256, files.stat, files.text_count, files.line_count, files.word_count, files.text_stats. Todas 1.0.0, read_only; catálogo retorna somente interseção autorizada. |
| Perfil POSIX | Disponível quando flags e operações por descritor necessárias existem. Rootfd vinculado à missão; não seguir links, não ler arquivos grandes ou fora da raiz. |
| Perfil Windows | windows_preflight/native/mission: sondas e adaptador restrito de laboratório; não anunciados como capacidades do core em Windows. Testes de doubles não são prova nativa. |
| Seleção-alvo | Contrato → capacidade e versão → perfis compatíveis → pré-condições/autoridade → adaptador elegível → verificador. Não há adaptador elegível: diagnóstico; não substituir silenciosamente operação. |
| Aprendizado atual | OperationalExecutor registra experiência de leituras verificadas, isolada por escopo. Ela não altera política. Alvo: usar desempenho comprovado para ordenar adaptadores elegíveis, nunca para autorizar. |
Modelo local leve opcional apenas para sugerir rota; não substitui adaptador nativo, prova ou autorização. O desenho universal é extensível, mas cada plataforma/capacidade precisa de teste real antes de ser anunciada.
Rastreio: experience.py, windows_preflight.py, windows_native.py, windows_mission.py, core.py.
## Exemplo de execução e recibo
Cenário ilustrativo compartilhado: EXEGESE compilou uma medição de linhas de b.txt para missão autorizada de busca. A meta ≥ 10 linhas pertence ao ÍMPETO.
| Elemento | Regra de funcionamento |
|---|---|
| Receber | files.line_count 1.0.0; path=b.txt; read_only; depende da listagem task-001; chave e escopo vinculados. |
| Conferir | Política local permite; a identidade de b.txt está na listagem comprovada; raiz física e orçamento válidos; não há colisão. |
| Executar | Adaptador POSIX observa arquivo regular contido na raiz; mede linhas; repete a observação para conferir consistência. |
| Recibo | Exemplo: 12 linhas e verificação aprovada, command_sha256 e IDs correlacionados, adaptador/versão, horários e evidence. Não importa se a meta era 10 ou 20. |
| Devolver / retomar | ÍMPETO aplica 12 ≥ 10. Se perder resposta, lookup recupera recibo persistido; se não houver prova, missão não pode declarar sucesso. |
Provas ilustrativas, não uma execução. Exemplos JSON existentes em exemplos/command.json e exemplos/result.json são fixtures, sem autorização operacional.
## Critérios de aceite (proposta, não resultados)
| Critério | Condição |
|---|---|
| A1 — responsabilidade | Para cada decisão, identificar se é ÍMPETO, EXEGESE ou Executor. Nenhum componente pode ampliar autorização por interpretação. |
| A2 — prova | Cada critério precisa de evidência correlacionada; falha, incerteza, esgotamento e conclusão permanecem distintos. |
| A3 — continuidade | Reiniciar em fronteira de despacho, consultar estado durável e não repetir efeitos desconhecidos; efeito, escopo e limites permanecem. |
| A4 — interface | Cada controle deve refletir estado real e revisão; sem backend, mostrar indisponível. Toda tela representa dados da fonte indicada, não estimativa verde. |
| A5 — arquitetura antes de expansão | Priorizar as lacunas lógicas registradas nesta especificação, validar casos de decisão e refinamento do contrato existente antes de adicionar capacidades. |
