# Executor Universal — roadmap e plano de homologação

Estado: roadmap histórico D0; checkpoints D1, D2, D3 e D4 ao final (candidatos testados localmente).

| Rodada | Entrega candidata | Gate |
|---|---|---|
| D0 | Arquitetura, schemas, fixtures e matriz de capacidades | integração documental coerente |
| R1 | Núcleo, policy gate, registry e adaptadores read-only Windows/Linux | contratos, recibos reais, negativos de escopo |
| R2 | Sandbox reversível, idempotência, timeout, journal, reconciliação | falha em qualquer fronteira sem duplicar efeito |
| R3 | EXEGESE e ÍMPETO por API local; Gerente e MOTRIZ (contratos) | missão sandbox com recibo e replay |
| R4 | macOS, APIs e ferramentas especializadas por adaptador | prova real independente por plataforma; sem declarar outras |
| R5 | Aprendizado de seleção de capability/adapter e CAIN consultivo | holdout, controle, validação e rollback |
| R6 | Studio, instalador único, update e documentação de operação | CI, prova física por plataforma, reversão |
| R7+ | Docker, navegador, Android, servidores e hardware por lotes | contrato, isolamento e ensaios específicos; não promover sem acesso |

## Testes mínimos

| ID | Caso | Resultado exigido |
|---|---|---|
| E-T01 | Mesmo contrato de listagem em Windows/Linux reais | equivalência semântica de recibos, diferenças de plataforma explicitadas |
| E-T02 | Adaptador incompatível ou capability ausente | blocked, sem efeito |
| E-T03 | Path traversal, symlink/junction para fora da raiz | rejeição, zero leitura externa |
| E-T04 | Argumentos extras, schema inválido, tipo incorreto | rejeição antes de executar |
| E-T05 | Autorização expirada, escopo divergente, efeito não permitido | bloqueio antes do efeito |
| E-T06 | Repetição idempotente / chave com comando diferente | mesmo recibo / rejeição |
| E-T07 | Duas leases concorrentes | um worker ativo, fencing respeitado |
| E-T08 | Queda antes/entre/depois de efeito/receipt | reconciliation; sem retry indevido |
| E-T09 | Timeout, cancelamento, CPU/RAM excedida | estado coerente e limpeza de recursos; efeito incerto registrado |
| E-T10 | Ferramenta sai 0 com pós-condição falsa | failed/uncertain, não succeeded |
| E-T11 | Recibo adulterado ou outro escopo | rejeitado e não treinável |
| E-T12 | Texto de entrada tenta executar shell/controlar política | dado, nenhuma ação nova |
| E-T13 | Mudança de plataforma, versão e dependência desconectada | adaptador correto ou blocked |
| E-T14 | Backup e compensação autorizada em sandbox | restaurar hash anterior, preservar logs |
| E-T15 | Regressão instalada, update e rollback | dados privados preservados e binário verificado quando houver |
| E-T16 | Integração real com EXEGESE e ÍMPETO | ação específica e receipt; nenhuma nova tarefa inventada pelo Executor |

## Validação e métricas

Primeiro conjunto: 30 fixtures por plataforma homologável, 10 cabíveis read-only, 10 negativos, 10 falhas/recovery, com verificação independente. Não contar testes simulados como efeito físico. Medir taxa de sucesso verificado, falso sucesso, rejeição correta, latência p50/p95, uso de recursos, integridade, duplicação, reversibilidade, cobertura de catálogo. Gate obrigatório: todos os negativos de segurança, zero efeito fora do escopo/duplicação e zero falso sucesso. Comparar adapter vA/vB na mesma capacidade e entrada. Registrar erros reais, bloqueios e condições ambientais, PTSA.

## Entrega e controle

Sem executor ilimitado. Cada expansão é uma candidata com schema, provas, autorização, dependências e revisão, não instalação automática. Installer/CI/documentação e testes de atualização com backup. Releases por plataforma com estado explícito; não declarar que funciona no macOS, Android ou hardware se só houve fixture ou Linux CI. Preservar dados e rollback. Autonomia de missão pertence ao ÍMPETO, interpretação ao EXEGESE.

## Checkpoint D1 — candidato local

Adaptador de leitura POSIX validado em Linux; Windows/macOS, outros tipos de sistemas, IPC autenticado, cancelamento robusto, efeitos de escrita e descoberta de adaptador pendentes. Evidência: [VERIFICACAO-D1.md](VERIFICACAO-D1.md). Próxima rodada: DAG/lease/reconciliação, gramática tipada mais ampla e adaptador Windows em laboratório autorizado, sem afirmar suporte antes da prova.

## Checkpoint D2 — candidato local

Adaptador POSIX com detecção de APIs requeridas; Linux testado, Windows/macOS/Android e demais adaptadores não implementados/testados. Futuro: adaptador Windows validado em laboratório e catálogo de descoberta autenticado. [Evidência D2](VERIFICACAO-D2.md). Próximo corte: ampliar descoberta de tarefas e capacidades, ensaios com alternativas autorizadas e interfaces independentes para BIM e CAIN. Preparar e validar adaptador Windows em ambiente físico apropriado antes de afirmar suporte.

## Checkpoint D3 — candidato local

Linux POSIX testado; sonda de Windows simulada recusa adaptador. Windows real requer implementação e ensaio de isolamento, ainda não há agente Windows. [Evidências](VERIFICACAO-D3.md). Próximo corte: envelopes de proposta e de feedback por receptor, ampliação de metas verificáveis e integração real em laboratório com CAIN/BIM, homologação Windows em ambiente apropriado.

## Checkpoint D4 — candidato local

Operações POSIX read-only D3 preservadas; sem adaptador Windows homologado, sem servidor remoto, sem shell arbitrário, sem instalações ou escrita nos alvos. [Evidências](VERIFICACAO-D4.md). Próximo corte: conector real do portfólio com autorização/configuração explícita, ampliar classes de missões e exploração, testar classificação de erros de interpretação e aprendizagem independente. Preparar adaptador Windows em ambiente apropriado e homologar antes de declarar suporte.

## Checkpoint D5

Ranking é recomendação, não substituição semântica nem alteração da política; não aumenta autorização nem instala adaptador. POSIX read-only; Windows não homologado. [Evidências](VERIFICACAO-D5.md). Próxima rodada: preparar conector de propostas real do portfólio, mais metas verificáveis, adaptador Windows em ambiente apropriado. Gate documental: documento de Word com diagramas desenhados e conferidos em cada versão de arquitetura, junto do README e Markdown técnico.

## Checkpoint D6

35 testes próprios, 5 novos. UTF-8/crlf, vazio, binário, path traversal, symlink, dependência/pertinência do candidato, replay e limite da onda. Operações em arquivos temporários reais de Linux.

Próximo: adaptador Windows isolado em laboratório autorizado, validação de recursos e ampliação criteriosa de capacidades e efeitos; sem declarar Windows antes dos ensaios. [Provas](VERIFICACAO-D6.md). [Arquitetura Word](ARQUITETURA-D6.docx).

## Checkpoint D7

41 testes próprios, 6 novos. Unicode, vazio, NUL, tamanho excessivo, symlink, traversal, escopo divergente, catálogo, idempotência, recusa simulada Windows. Arquivos temporários reais em Linux.

D8: módulo Windows read-only em ambiente de teste autorizado e provas de rejeição de reparse points, identidade de raiz, concorrência e rollback; novas capacidades com verificadores próprios. [Evidências](VERIFICACAO-D7.md), [Word](ARQUITETURA-D7.docx).

## Checkpoint D8

47 testes próprios, 6 novos. Métricas reais Unicode/CRLF, buffer vazio, NUL, inválido, tamanho excessivo, symlink e traversal; replay idempotente; núcleo reproduz métricas anteriores. Preflight recusa DOS, caminhos e colisões case-insensitive; nenhum acesso a Windows.

D9: implementar I/O nativo Windows isolado em laboratório real, validar handles/raiz/reparse/hardlinks e provas; ampliar verificadores sem atribuir suporte antes do gate. [Evidências](VERIFICACAO-D8.md), [Word](ARQUITETURA-D8.docx).

## Checkpoint D9

53 testes próprios, 6 novos. Double de API: duas aberturas e fechamentos, leituras e métricas; recusa raiz divergente/reparse, filho reparse, múltiplos links, volume distinto, tamanho excessivo, alteração de metadados entre observações, mudança de identidade, nomes inseguros. NativeWindows recusa Linux; catálogo Windows não habilitado. Nenhum teste chamou a API Windows real.

D10: executar ensaio nativo em Windows autorizado, revisar assinatura ABI/handling de erros e identidade do volume, concorrência e reparse na raiz/ancestrais; implementar binding de raiz, autorização por missão, recibos e integração do catálogo apenas após gate. [Evidências](VERIFICACAO-D9.md), [Word](ARQUITETURA-D9.docx).

## Checkpoint D10

60 testes próprios, sete novos. POSIX real em temporários: hash/tamanho estritos, idempotência e catálogo mínimo; path, tarefa, capacidade e escopo divergentes recusados antes de recibos. Digest/tamanho incompatíveis retornam falha, sem evidência de sucesso; binding impede alterar perfil no mesmo DB. Critério dinâmico recusado. Sonda Windows em double: autorização de tarefa/caminho, duas observações e resultado de critério, sem recibo; recusa dependências sem prova. Nenhuma chamada Windows real.

D11: executar os ensaios Windows D9/D10 em laboratório autorizado, validar identidade de raiz e concorrência reais, recibos e dependências; avaliar efeitos reversíveis em sandbox separada sem promover automaticamente. [Evidências](VERIFICACAO-D10.md), [Word](ARQUITETURA-D10.docx).

## D11 concluída no candidato

69 testes locais, nove novos em diretórios temporários POSIX reais. Criação, repetição, rollback, pré-existência, symlink/hardlink, alteração de conteúdo, substituição, vínculo da raiz e falha de escrita verificados.

246 testes unitários e de integração aprovados (64 EXEGESE, 69 Executor, 113 ÍMPETO); 24 novos e 222 regressões. Três verificações D0 adicionais de formato (3 schemas, 3 fixtures, 7 negativos, 3 hashes e correlação de IDs por repositório). Laboratório Linux/POSIX; sem CI remota.

### D12 proposta

Reconciliação explícita de estados incertos, verificação de pós-condições após reinício e primeira bancada Windows autorizada. Só depois avaliar contrato de escrita integrado.

**Não homologado:** API local opt-in, fora do catálogo e de receipts RPC. Não há proteção contra processo hostil com mesmo UID; verificação/unlink não atômicos. Sem Windows nativo ou escrita em arquivos pessoais.

## D12 concluída no candidato

79 testes locais, dez novos: oito de reconciliação POSIX e dois gates da bancada Windows. Falhas reais injetadas em escrita, fsync e unlink; identidade desconhecida, parcial ou substituída não foi adotada. O ensaio Windows recusou execução no Linux.

269 testes unitários e de integração aprovados (70 EXEGESE, 79 Executor, 120 ÍMPETO); 23 novos e 246 regressões. Três verificações D0 adicionais de formato. Laboratório Linux/POSIX, sem CI remota.

### D13 proposta

Testar crash real em subprocesso, revisão de invariantes e primeira execução da bancada Windows em ambiente autorizado.

**Não homologado:** Não repara conteúdo parcial, não escreve ou remove na reconciliação e não prova autoria de remoção por ausência. Confirmação externa de parada, raiz exclusiva; Windows nativo e RPC de escrita pendentes.

## D13 concluída no candidato

87 testes locais, oito novos. Cinco testes de lote; três subprocessos encerrados abruptamente: criação completa recuperável, um byte parcial preservado, reversão após unlink reconciliada. Testes POSIX reais em raízes temporárias.

289 testes unitários e integrados aprovados (76 EXEGESE, 87 Executor, 126 ÍMPETO); 20 novos e 269 regressões. Três verificações D0 adicionais de formato. Laboratório Linux/POSIX, sem CI remota.

### D14 proposta

Journal de lote durável com progresso, validação de degradação e bancada Windows nativa sob autorização.

**Limites:** Rollback de grupo não é atômico; itens anteriores podem já ter sido removidos. Confirmação de parada externa e raiz privada exclusiva. Não protege de processo hostil do mesmo UID. Sem Windows nativo ou RPC de escrita.

## D14-design.1 — prioridade de revisão documental

Consultar [arquitetura lógica consolidada](ARQUITETURA-LOGICA-D14.md), [telas](TELAS-D14.md) e [Word com desenhos](ARQUITETURA-D14.docx). O plano de desenvolvimento neste ciclo é validar decisões, estados, limites e prova antes de ampliar funcionalidades. D13 continua o runtime candidato; nenhuma interface implementada nesta revisão.

## D15 — coerência de decisão por prova

A idempotência já persistia resultados, mas replay e lookup retornavam o conteúdo salvo sem recomputar a prova completa; dependências aceitavam recibo de sucesso sem conferir seu hash. D15 revalida observação nova e recibo anterior, sem repetir execução para reparar um registro divergente.

[Word com desenho](ARQUITETURA-D15.docx), [regras lógicas](ARQUITETURA-LOGICA-D15.md), [evidência](VERIFICACAO-D15.md). Maquetes D14 preservadas. Prioridade: validar lógica e continuidade antes de ampliar capacidades.

## D16 — coerência de metas e redução

Recusar política estática contraditória no adaptador estrito antes de abrir raiz/banco; manter autoridade e comprovação independentes.

[Word com desenhos](ARQUITETURA-D16.docx), [arquitetura lógica](ARQUITETURA-LOGICA-D16.md), [evidência](VERIFICACAO-D16.md). Sem ampliar capacidades; maquetes D14 e provas D15 preservadas.

## D17 — continuidade e recuperação

Diferenciar falha de acesso à infraestrutura de negação explícita, sem retornar ausência fictícia de recibo ou mudar a validação local.

[Word com desenhos](ARQUITETURA-D17.docx), [arquitetura lógica](ARQUITETURA-LOGICA-D17.md), [evidência](VERIFICACAO-D17.md). Maquetes e arquitetura D14–D16 preservadas, sem extensão de capacidades.

## D18 — prova persistida e consistência

Não confundir ausência da chave com ausência de recibo da tarefa. Recusar identidade duplicada ou predecessor com mais de uma prova válida sem replay nem mudança de autorização.

[Word com desenhos](ARQUITETURA-D18.docx), [arquitetura lógica](ARQUITETURA-LOGICA-D18.md), [evidência](VERIFICACAO-D18.md). Maquetes e arquitetura D14–D17 preservadas, sem extensão de capacidades.

## D19 — coerência de prova

Proteger journal, replay, predecessor e telemetria com a prova comum; não persistir cronologia invertida nem contabilizar incerteza como falha.

[Word com desenho](ARQUITETURA-D19.docx), [arquitetura lógica](ARQUITETURA-LOGICA-D19.md), [evidência](VERIFICACAO-D19.md). Maquetes e arquitetura D14–D18 preservadas, sem extensão de capacidades.


## D20 — validação integrada e matriz de homologação (29/12/2026)

Um predecessor só pode liberar a tarefa seguinte se sua evidência cumprir a política estática local. O hash coerente de um recibo não basta quando o caminho, o valor ou o limite físico da observação diverge do critério autorizado.

397/397 testes locais (384 anteriores + 13 novos); dez dos treze casos falhavam na D19. Três verificações D0 de formato também aprovadas. 116/116 testes (111 anteriores + 5 novos); 4/5 casos novos não passavam na D19.

Ensaio real IPC: nove critérios estáticos, sete capacidades de leitura, uma semente de listagem. Aprovação explícita; pausa com três tarefas concluídas, reabertura de SQLite, retomada até nove; nove traduções, nove recibos e nove registros de journal; nova retomada não repete trabalho; arquivo intacto. Serviço de relógio D12: finished / 1 poll / completed / 1 passo reservado.

Linux/POSIX de laboratório, não instalação homologada. Sonda Windows nativa recusada neste host (exit 2, executed=false, homologated=false); macOS, Windows real, BIM e CAIN reais não homologados. Sandbox permanece API separada, não RPC. Maquetes D14 não são GUI funcional. Sem expansão de efeitos, APIs, capacidades, esquema ou bancos; sem migração nem alteração de histórico terminal. Hash não é assinatura nem prova contra adulteração arbitrária do banco.

Executar ensaio Windows nativo com ambiente autorizado; sondas não equivalem à homologação do adaptador RPC. Consulte [arquitetura lógica](ARQUITETURA-LOGICA-D20.md), [Word com diagrama](ARQUITETURA-D20.docx) e [verificação](VERIFICACAO-D20.md).


## D21 — perfil Windows candidato (29/12/2026)

Conectar a sonda de leitura Windows ao ciclo de execução já existente. WindowsExecutor usa o núcleo de recibos, dependências, orçamento e idempotência, mas só é escolhido por configuração local explícita. O padrão POSIX permanece idêntico.

O candidato exige Windows nativo, configuração local aprovada, raiz absoluta em disco fixo NTFS, identidade de volume/arquivo explícita, missão estática e somente leitura. Seis capacidades existentes (SHA-256, tamanho, ocorrências, linhas, palavras e estatísticas); oito critérios. Não inclui listagem, busca dinâmica, escrita, shell, rede ou aprendizado operacional Windows. O perfil padrão POSIX e seus vínculos históricos permanecem.

128/128 testes (116 anteriores + 12 novos). 412 testes locais: 397 regressões da D20 e 15 novos casos. Três verificações D0 de formato. Os testes do novo perfil usam doubles da API ou a recusa real em Linux; não comprovam a execução Win32.

Ensaio exemplos/windows_d21_lab.py --allow-native: bancada de fixtures temporárias com RPC real, oito critérios previstos, dependência, rejeição de caminho não concedido, hardlink, raiz divergente e replay/lookup. Executado neste host: exit 2, executed=false, homologated=false. Sondas D9/D10 continuam separadas.

Sem homologação nativa, nenhuma alegação de segurança absoluta, proteção contra adulteração arbitrária de SQLite ou prazo rígido durante chamadas síncronas. O banco candidato não aceita o vínculo POSIX. Telas D14 continuam maquetes; BIM/CAIN/Gerente e macOS não homologados. Sem merge, instalação, migração ou novo efeito.

Próximo gate: executar o ensaio em Windows nativo autorizado. Consulte [lógica](ARQUITETURA-LOGICA-D21.md), [Word](ARQUITETURA-D21.docx), [verificação](VERIFICACAO-D21.md).


## D22 — continuidade comprovada em laboratório (29/12/2026)

O Executor D21 é executado como worker real em novo processo a cada RPC. O adaptador local escolhido verifica a autorização, dependências e raiz. Ao terminar a tarefa 3, grava recibo e prova antes de retornar. A queda do coordenador não apaga esse resultado; lookup devolve a mesma evidência sem nova observação.

416/416 testes locais (412 regressões D21 + 4 casos novos do ÍMPETO), três verificações D0 de formato. Ensaio POSIX em processos separados: 8 critérios/6 capacidades, 8 traduções/recibos/journals, 10 ticks. Windows real (CI 52577969251, Python 3.12): aprovado, mesmos 8 critérios, 6 capacidades, 8 traduções, 8 recibos, 8 journals, 10 ticks e zero reexecuções. O laboratório não homologa produção.

Escopo: leitura estática de a.txt em fixture própria, cadeia de oito tarefas, máximo de uma tentativa por tarefa, limite de dez reservas, prazo de missão de 300 s. A raiz Windows exige autorização local e identidade NTFS conforme D21; sem fallback. Nenhuma escrita no alvo, shell, rede operacional, busca dinâmica, nova capacidade, schema ou migração.

Não foi alterado nenhum núcleo de produção, schema, prova comum ou lógica de critérios. A bancada não prova tolerância a falta de energia, corrupção de SQLite ou concorrência externa. O lookup indisponível foi injetado deliberadamente; a morte do processo foi real. BIM/CAIN/Gerente, GUI funcional, macOS e instalação no PC do usuário ainda não homologados.

Próximo gate: Validar o mesmo comportamento com serviço por eventos e maior variedade de missões estáticas autorizadas; manter o perfil candidato. Consulte [lógica](ARQUITETURA-LOGICA-D22.md), [Word](ARQUITETURA-D22.docx), [verificação](VERIFICACAO-D22.md).


## D23 — proatividade supervisionada (29/12/2026)

O Executor continua restrito ao comando previamente admitido, ao perfil explícito e ao escopo da fixture. A supervisão do ÍMPETO impede novas reservas após revogação. O trabalho já admitido pode terminar; o recibo confirmado é preservado mesmo durante cancelamento cooperativo.

423/423 testes locais (416 anteriores + 7 novos no ÍMPETO; quatro casos reproduziram falhas na D22), três verificações D0. POSIX: quatro cenários, 17 critérios autorizados, 15 recibos e traduções, 15 reservas, duas tarefas canceladas, zero reexecução. CI Windows 52585636131 aprovada, mesmos quatro cenários. Regressão do ensaio D22 no Windows aprovada: 8 recibos, 10 ticks, recuperação por consulta sem reexecução.

Somente fixtures criadas pela bancada, seis capacidades estáticas já existentes, perfis locais explícitos POSIX e Windows NTFS. Eventos não contêm instruções: a regra fixa carteira, fonte/tipo ou instante, cota, quantum e limite. O rótulo de origem é local confiável, não autenticação de rede. Sem daemon instalado, auto-start, escrita no alvo ou capacidade nova.

Revogar impede reservas seguintes, não interrompe o quantum já admitido nem cancela a missão. Cancelar é comando cooperativo separado. Uma reserva pendente ou proprietário presente impede fechamento automático. Não há homologação de produção, GUI funcional, macOS ou BIM/CAIN/Gerente; testes não equivalem a tolerância a falha elétrica/concorrência arbitrária.

D24: ligar as maquetes D14 ao estado real e controles locais existentes, começando por painel operacional, interpretação e recibos; não criar capacidades adicionais. Consulte [lógica](ARQUITETURA-LOGICA-D23.md), [Word](ARQUITETURA-D23.docx), [verificação](VERIFICACAO-D23.md).


## D24 — 29/12/2026

O console abre apenas o adaptador configurado e um journal existente, em modo somente leitura. Consulta catálogo e recibos pelo comando canônico já emitido, usando a mesma verificação e o vínculo da raiz. Não executa nem restaura arquivos.

132/132 testes locais (4 novos); 435/435 na tríade, 12 novos e três verificações D0. POSIX: modelos reais com 3 critérios, 3 traduções, 3 recibos, 3 reservas, pausa após primeiro recibo, retomada no host, sem reexecução. Windows: nove abas e controles reais exercitados, sem erro de callback; mesmos resultados. Prévia não persistida, lookup não executou, revisão obsoleta recusada, arquivos intactos. Não houve captura de tela nem validação visual no PC do usuário.

Perfis base POSIX e candidato Windows configurados; perfil com learning_db não suportado nesta estação. Nenhuma execução por UI, sandbox, rollback, telemetria ou alteração de política. Recibo verificado não comprova objetivo global.

Sem alteração de schema, nova capacidade RPC, instalação, homologação ou merge. Próximo D25: integração de host em ambiente de teste, reaproveitando autorizações e fábrica de serviço existentes. [Word](ARQUITETURA-D24.docx), [telas](TELAS-D24.md), [lógica](ARQUITETURA-LOGICA-D24.md), [evidência](VERIFICACAO-D24.md).
## D25 — entrega confirmada do Gerente

0.1.0-d25.candidate.1, 29/12/2026. O motor recebe exclusivamente contratos tipados do EXEGESE, não a ficha de desenvolvimento nem seu caminho de destino. A execução usa o adaptador local selecionado explicitamente, delimitação de raiz e capacidade, efeitos read-only e recibo verificável. Na retomada, consulta recibos já persistidos sem repetir comando. O Executor não administra pedidos nem decide a próxima tarefa.

POSIX: três critérios, três traduções, três recibos, três reservas; pausa após o primeiro recibo, retomada na mesma ativação, arquivos intactos. Sete testes D25 aprovados. Regressão: 442/442 testes (ÍMPETO 205, EXEGESE 105, Executor 132). Windows D25: aprovado (CI 52609693908, job 162796436798; mesmos três recibos e retomada). Código novo somente no ÍMPETO; EXEGESE e Executor permanecem com os motores D24 testados. Ensaio isolado com a função real montar_pedido e serialização Markdown do BIM fixadas por commit/blob. Modelo, normalização e descoberta de projeto isolados; nenhuma fila real, voz, Ollama, instalação ou homologação. O host confiável tem de associar explicitamente uma missão pré-aprovada ao pedido e confirmar a revisão completa. O identificador da fonte e o digest não autenticam um host remoto.

Próximo: ligação à confirmação real do BIM, sem fila duplicada; CAIN somente após validar o host.
## D26 — confirmação vinculada do Gerente

0.1.0-d26.candidate.1, 29/12/2026. Executor Universal mantém os adaptadores nativos de leitura. Não recebe texto falado, credenciais ou a ficha do Gerente como comandos. A tarefa traduzida passa por verificação de escopo, capacidade e vínculo; o recibo persistido é devolvido ao ÍMPETO. Após uma pausa, a recuperação explícita mantém o mesmo evento e consulta provas existentes. O Gerente lê o estado dos journals, não deduz conclusão de uma confirmação.

448/448 testes locais (211 ÍMPETO, 105 EXEGESE, 132 Executor; seis novos). POSIX: confirmação real por texto no Gerente BIM candidato, três interpretações, três recibos, três reservas, pausa e retomada explícita sem reexecução, arquivos intactos. Cinco repetições D23 de revogação durante execução aprovadas. Windows D26: aprovado (CI 52623848815); cinco repetições D23 aprovadas. D22/D23/D25 Windows aprovadas nesta execução. A causa da falha D23 anterior não foi isolada.

Configuração local explícita; sessão fixa uma ficha e uma missão aprovada somente leitura. Não há seleção de missão por voz, autenticação do locutor, novo motor, instalação automática ou alteração da fila legada. A revisão completa retorna nos dados da conversa; não houve nova tela, teste de microfone ou ativação no PC do usuário.

Código testado: ÍMPETO `81e457b33e16555cd6af5d4b15b69847784cf64b`; BIM `cd13ac2ff1d264542b6c9f92df2fb2ae3e70a26b`; EXEGESE `5d1489bfecd0cce462cc25662de971194d08bbee`; Executor `2dd3ddf7a239d3dab62a7f2ad6c416fa671e4fbd`. [Candidato BIM](https://github.com/douglascorreacavasso/BIM---o-Jarvis/pull/3); [CI Windows D26](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52623848815).

Próximo: proposta criativa CAIN sem ampliação automática de autorização; validação do bootstrap local BIM.

## D27 — Execução de alternativas autorizadas

0.1.0-d27.candidate.1, 29/12/2026. O Executor recebe somente o contrato do EXEGESE. No perfil POSIX de busca, a dependência de listagem e o escopo limitam a contagem de linhas. O perfil Windows D21 ainda não suporta a busca dinâmica: recusar, não substituir silenciosamente.

O serviço D12 aceita CAIN somente mediante configuração local aprovada e imutável: porta em loopback, ID de instância, modelo e timeout. O perfil fica incluído na revisão D26. A primeira onda usa a ordenação determinística; depois de uma onda sem alvo, o ÍMPETO pode consultar o CAIN apenas se restarem pelo menos duas alternativas elegíveis. A resposta deve ser uma permutação exata dos índices, sem novos candidatos. O journal já existente registra a decisão e o hash da ordenação; recusa mantém a ordem anterior. Não há alteração de autorização, efeitos ou schemas.

Ensaio integrado Linux e Windows HTTP D27 aprovado: CI 52641888118. No Linux, cinco missões de fixture, 19 traduções, recibos e reservas: proposta válida 3, inválida/instância divergente/ocupado/desligado 4 cada. Pausa e retomada da primeira no mesmo evento, sem reexecução. Windows testou somente o HTTP real, aceitação e recusas, não missão dinâmica. O servidor CAIN v0.6.12 é real; somente o modelo Ollama foi simulado. Memória e arquivos de fixture intactos.

456/456 testes locais aprovados (219 ÍMPETO, 105 EXEGESE, 132 Executor); 14 focais aprovados três vezes após correção.

Contenção observada em status do Gerente após admissão (SQLite bloqueado): somente a observação é repetida por até cerca de 2 s; a conexão da carteira espera até 2 s por bloqueio transitório. BEGIN IMMEDIATE, leases, quotas e reservas não mudaram; nenhum reenvio de sinal. Diagnóstico D23 registra estados e motivos na bancada sem tolerar falhas.

D23 Windows falhou inicialmente em signal_pause_resume (52641887984); diagnóstico acrescentado e nova rodada 52646845207 aprovada. Após correção final, Windows D22 (52646992355), D23 (52646992293) e D26 (52646992302) aprovados, com cinco repetições da revogação. D25 (52646845261) aprovado na rodada intermediária. A causa específica da falha D23 anterior permanece não isolada.

O CAIN recebe nomes relativos elegíveis, hash e critério tipado de linhas; não conteúdo, caminhos absolutos, credenciais ou texto do usuário. O ID de instância é correlação local, não autenticação. Timeout HTTP de inatividade de até 20 s, não garantia de prazo total; prazo e lease da missão são revalidados antes da materialização. A sugestão não demonstra criatividade generalizada. O perfil Windows D21 não oferece listagem dinâmica / dependências; não há fallback automático. O bootstrap no BIM instalado, o Ollama real e a homologação permanecem pendentes.

Código D27 integrado: ÍMPETO `a2a6095c1b2bda136a4e82ecc745ef0219469e14`, EXEGESE `0363a2aa0741ff863a2ef3d8fb3c1b16cb58b0de`, Executor `a3692370192fcf86b0f421dc446fa1cacf390dee`, CAIN `98346ff39b085ac3a330559a832c376478271951`. Correção de contenção/testes: ÍMPETO `d8bdbe09bc0b23b3daebd35f0d58e588f8993804`. [CI D27](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52641888118).

D28: fechar a lacuna de listagem dinâmica e dependências no adaptador Windows nativo, sem relaxar identidade da raiz, vínculos e recibos; depois validar bootstrap do BIM e modelo real.

## D28 — Busca nativa NTFS com dependências

0.1.0-d28.candidate.1, 29/12/2026. O novo WindowsDynamicExecutor usa o handle da raiz NTFS autorizada. A enumeração e cada leitura são verificadas em duas observações. O Executor não inventa metas; ele emite a prova que permite ao ÍMPETO continuar.

O perfil Windows dinâmico D28 é selecionado explicitamente em configuração local vinculada à missão e à identidade NTFS da raiz, com windows_candidate.profile = "dynamic-d28", approved = true e root_identity = [volume, índice]. O perfil D21 continua estático e não aceita missão dinâmica. Sem fallback automático e sem ampliação de efeitos: somente leitura, um critério de busca, files.list + capacidade correspondente (line_count, text_count ou sha256). O catálogo deriva da configuração local e não de instruções remotas.

CI Executor Windows D28 52648846054: três buscas reais NTFS (linhas, literal, SHA-256), seis recibos com consulta e replay preservados; recusas antes do predecessor e para nomes não listados. Symlink realmente criado e excluído, hardlinks excluídos, excesso de entradas e identidade divergente recusados. D21 estático aprovado, oito recibos, também no CI 52648845944. Arquivos de fixture intactos.

469/469 testes locais aprovados: 219 ÍMPETO, 105 EXEGESE, 145 Executor (13 novos D28).

CI Windows integrado D28 52648998169: cinco missões concluídas, 19 traduções, 19 recibos e 19 reservas. Proposta válida: 3 etapas, demais: 4. Pausa/retomada sem nova ativação; servidor HTTP CAIN real, Ollama simulado.

CI regressão D27 52648997897 aprovado no Linux e no transporte Windows. D21 Windows também aprovado em 52648845944. D28 não altera lógica do ÍMPETO ou EXEGESE; estende a bancada integrada e perfil do Executor.

A listagem não é um snapshot atômico e não fixa a identidade de cada arquivo entre tarefas: os nomes comprovados são reabertos e revalidados na execução. Prazo cooperativo entre chamadas síncronas; não é cancelamento de I/O de kernel. Somente raiz única em disco fixo NTFS, nomes simples ASCII e leitura até 1 MiB, sem recursão, sem escrita, sem shell ou acesso a outro SO. Ollama real, bootstrap BIM instalado, macOS e homologação continuam pendentes.

Executor código candidato `0fbe170d9f2fbb1caa74537f67f2eae8294d8ae4`; ÍMPETO bancada `74e793251ca602edef0d67dc782e6d7572f05ee7`; EXEGESE contrato inalterado `85a42119e7726d812fea6f715109df05084db920`; CAIN inalterado `98346ff39b085ac3a330559a832c376478271951`. [CI Executor D28](https://github.com/douglascorreacavasso/EXECUTOR-UNIVERSAL/actions/runs/52648846054); [CI tríade D28](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52648998169); [CI D27 regressão](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52648997897).

D29: validar provisionamento do host BIM e do CAIN com modelo Ollama real em ambiente local autorizado, mantendo as fronteiras da tríade e os perfis por capacidade. Não instalar nem ativar automaticamente.
