# EXECUTOR UNIVERSAL — arquitetura lógica D20

29/12/2026. Candidato `0.1.0-d20.candidate.1`.

Um predecessor só pode liberar a tarefa seguinte se sua evidência cumprir a política estática local. O hash coerente de um recibo não basta quando o caminho, o valor ou o limite físico da observação diverge do critério autorizado.

## Decisão e invariantes

| Regra | Decisão |
|---|---|
| Política independente | StaticGrants encontra a concessão por ID, capacidade, entradas e predicado locais; não reconstrói comando desconhecido. |
| Prova | Conferir correlação, hash, observação pelos inputs reais e critério; rejeitar tamanho, caminho ou contagem impossível, mesmo com digest recalculado. |
| Resultado | Dependência inválida bloqueia antes de observar. ValidationError RPC retorna invalid. Perfil legado sem grants mantém validação conservadora D19. |

## Fluxo de decisão

![Fluxo D20](diagramas/D20-logica.png)

Fontes [DOT](diagramas/D20-logica.dot) e [Mermaid](diagramas/D20-logica.mmd).

## Aceitação e homologação

397/397 testes locais (384 anteriores + 13 novos); dez dos treze casos falhavam na D19. Três verificações D0 de formato também aprovadas. 116/116 testes (111 anteriores + 5 novos); 4/5 casos novos não passavam na D19.

Ensaio real IPC: nove critérios estáticos, sete capacidades de leitura, uma semente de listagem. Aprovação explícita; pausa com três tarefas concluídas, reabertura de SQLite, retomada até nove; nove traduções, nove recibos e nove registros de journal; nova retomada não repete trabalho; arquivo intacto. Serviço de relógio D12: finished / 1 poll / completed / 1 passo reservado.

| Perfil | Resultado |
|---|---|
| IPC real, perfil estático | 9 critérios / 7 capacidades; 3 + 6 ticks; 9 provas; sem replay. |
| Serviço por relógio | Lab D12: finished, 1 poll, completed, 1 reserva. Não é daemon instalado. |
| Portabilidade e integrações | Windows recusado neste host; macOS, BIM e CAIN não homologados. |
| Interface | D14: telas desenhadas; APIs de domínio testadas, GUI pendente. |

## Correspondência das telas D14 e API real

| Área desenhada | Backend existente |
|---|---|
| Ambiente e capacidades | platform_profile, catalog, binding; POSIX testado, Windows não homologado. |
| Execuções e sandbox | _check, _dependencies, execute; sandbox separado do IPC. |
| Recibos e recuperação | receipts, lookup, OperationalExecutor; não repetir operação para reparar prova. |
| Política e adaptadores | StaticGrants e binding; verificar concessão local, não criar autoridade. |

Nenhuma tela implementada nesta rodada; manter maquetes e contratos D14.

## Limites e próximo gate

Linux/POSIX de laboratório, não instalação homologada. Sonda Windows nativa recusada neste host (exit 2, executed=false, homologated=false); macOS, Windows real, BIM e CAIN reais não homologados. Sandbox permanece API separada, não RPC. Maquetes D14 não são GUI funcional. Sem expansão de efeitos, APIs, capacidades, esquema ou bancos; sem migração nem alteração de histórico terminal. Hash não é assinatura nem prova contra adulteração arbitrária do banco.

Executar ensaio Windows nativo com ambiente autorizado; sondas não equivalem à homologação do adaptador RPC.

Código: static_grants.py: verified_predecessor; core.py: _dependencies; worker.py: handle. Testes: `testes/test_executor_d20.py`.
