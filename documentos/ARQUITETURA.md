# Executor Universal — arquitetura de software multiplataforma

**Design v0.1.0-draft.1 | 28/12/2026 | Estado: design original (D0); implementações parciais D1/D2/D3/D4/D5 abaixo.**

## 1. Propósito e responsabilidade

Realizar ações concretas solicitadas mediante contrato tipado e autorizado, em ambientes com capacidades instaladas/adaptadores comprovados. Adaptar a implementação ao sistema operacional, sistema de arquivos, API e recursos realmente disponíveis sem mudar o significado do contrato. Não é o interpretador, o gestor de missão, o Gerente do BIM nem um modelo de linguagem com shell. O termo universal refere-se à expansão por adaptadores, não à garantia de executar qualquer tarefa, em qualquer plataforma ou com qualquer privilégio.

### Requisitos funcionais

| ID | Requisito |
|---|---|
| E-F01 | Descobrir ambiente local autorizado: plataforma, arquitetura, versão, dependências, APIs instaladas, recursos e permissões; declarar snapshot com freshness. |
| E-F02 | Registrar manifestos e versões de capacidades com schema de entrada/saída, efeitos, restrições e verificadores independentes. |
| E-F03 | Receber contrato validado, verificar schema, autorização real, limite de tempo/recursos, alvo, entradas e precondições; negar desconhecidos. |
| E-F04 | Mapear capability a adaptador nativo de plataforma, sem mudar a intenção; fixar versão e registrar binding. |
| E-F05 | Executar somente operação declarada e autorizada, em worker isolado, com menor privilégio, limite e registro. |
| E-F06 | Verificar pós-condição e evidência real por verificador separado, produzir recibo correlacionado com contrato, estado e artefatos. |
| E-F07 | Chaves idempotentes, leasing e reconciliação de ações com efeito; queda após efeito não dispara nova ação automaticamente. |
| E-F08 | Cancelar/pausar em fronteira segura, respeitar budget e Gerente; resíduo e compensação explícitos, quando suportados. |
| E-F09 | Detectar falta de capacidade, versão, permissão ou sistema incompatível; solicitar interpretação/novo adaptador autorizado, sem bypass. |
| E-F10 | Aprender seleção de adaptadores/receitas validando em sandbox, grafo e modelos próprios; não aprender a ampliar autorização. |
| E-F11 | Proteger consumidores de saídas maliciosas, segredos, paths ambíguos, symlinks e argumentos não catalogados. |
| E-F12 | Suportar operação manual/CLI/API local e Studio para inspeção, logs, testes de adaptadores, status de capacidade e rollback. |

## 2. Arquitetura de software

```mermaid
flowchart TB
    X["EXEGESE / Gerente / operação manual autorizada"] --> API["Gateway local: autenticação, schema, idempotência"]
    API --> Policy["Policy gate: alvo, escopo, autorização e efeitos"]
    Detect["Environment probe: plataforma e capabilities"] --> Cat[("Registro de adaptadores versionados")]
    Cat --> Bind["Binding: capacidade → adaptador compatível"]
    Policy --> Bind
    Bind --> Q["Fila e broker: lease, recursos, timeout"]
    Q --> Worker["Worker sandbox / processo isolado"]
    Worker --> OS["Adaptadores SO / APIs / ferramentas / Docker"]
    OS --> Proof["Verificador independente"]
    Proof --> Receipt["Recibo: resultado, prova, hash, estado"]
    Receipt --> API
    Receipt --> Journal[("Journal e checkpoint")]
    Journal --> Recovery["Reconciliador: efeitos incertos"]
    Recovery --> Q
    Receipt --> Memory[("Experiência isolada por receptor")]
    Memory -. seleção validada .-> Bind
```

| Componente | Papel | Fronteira |
|---|---|---|
| gateway | valida envelope, autenticação, schema, dedup, versão | não interpreta NL |
| authorization_gate | verifica escopo, policy, vigência, alvo, effect class | referência de autorização não é credencial; resolve em autoridade local |
| environment_probe | detecta SO, arquitetura, dependências/capacidade frescas | não inventa compatibilidade, sem scanner em rede não autorizada |
| registry | lista manifestos, assinatura/proveniência, schema, verificador, versão | novos adaptadores só após revisão/ensaio |
| binder | escolhe adaptador compatível e versionado | não muda semântica nem privilegia |
| worker | processo isolado, sandbox, timeout, limitação de saída e recursos | sem execução de texto livre |
| verifier | mede saída/pre/pós e evidencia efeito; checa hash/contrato | exit code sozinho insuficiente |
| journal | transações, idempotência, leases, status, logs sanitizados | não guardar senha/token |
| recovery | reconcilia após interrupção, retry de leitura seguro, compensação autorizada | sem repetir efeito desconhecido |
| learning | estima melhor rota e registra experiências validadas | não promove código/credenciais nem altera gate |

## 3. Fluxograma de execução

```mermaid
flowchart TD
    A["Receber comando tipado"] --> B["Validar schema e contrato"]
    B --> C{"Autorização e escopo válidos?"}
    C -- Não --> N["Recibo blocked/refused: sem efeito"]
    C -- Sim --> D["Consultar ambiente e registro"]
    D --> E{"Capacidade compatível e fresca?"}
    E -- Não --> N
    E -- Sim --> F["Verificar precondições e idempotência"]
    F --> G{"Já executado / estado incerto?"}
    G -- Já confirmado --> H["Reapresentar recibo verificado"]
    G -- Incerto --> R["Reconciliar sem retry cego"]
    R --> I{"Efeito conhecido?"}
    I -- Não --> U["Recibo uncertain; aguardar revalidação"]
    I -- Sim --> J["Resolver resultado / retry autorizado"]
    G -- Novo --> K["Reservar recurso e lease"]
    J --> K
    K --> L["Executar operação tipada isolada"]
    L --> M["Verificar pós-condições independentemente"]
    M --> O{"Prova válida?"}
    O -- Sim --> P["Recibo succeeded + checkpoint"]
    O -- Não --> Q["Recibo failed/uncertain; preserva evidência"]
    P --> S["Retornar ao solicitante"]
    Q --> S
    N --> S
    H --> S
    U --> S
```

Não automatizar compensação destrutiva: requer política e autorização específica, com verificação da versão/estado atual.

## 4. Adaptadores e capacidades

Adaptador é plugin assinado/versionado que implementa uma interface fixa (proposta):

- `probe(context) -> CapabilitySnapshot`: executa somente verificações de diagnóstico declaradas; sem varredura contínua.
- `validate(command, context) -> ValidationResult`: parâmetros, escopo, caminho relativo, orçamento, efeitos.
- `execute(command, lease, context) -> OperationResult`: operação restrita, evidência mínima, timeout, revogação.
- `verify(command, operation_result, context) -> VerificationResult`: verificação separada (quando possível, outra implementação).
- `reconcile(command, journal, context) -> ReconciliationResult`: resolve se efeito ocorreu; sem efeitos por padrão.
- `compensate(plan, authorization, context)`: opcional e separadamente autorizado.

Manifesto: capability_id, contract_version, adapter_id/version, os/arch, dependency_requirements, input_schema, output_schema, effect_class, limits, allowed_roots/resource_types, sandbox_profile, verification_id, reconcile_support, compensation_support, provenance, test_receipts. Catálogo fechado e revisado; não aceitar plugins baixados de fonte desconhecida ou código autogerado sem validação.

### Matriz alvo (todos estados abaixo são planejados)

| Ambiente | Primeira capacidade | Estratégia | Validação |
|---|---|---|---|
| Windows | arquivos, atributos, processos do próprio serviço | Python stdlib/APIs do SO | Windows CI + máquina autorizada |
| Linux | arquivos, processos próprios, diagnóstico local | Python stdlib/POSIX | Linux CI + VM sandbox |
| macOS | arquivos, diagnóstico permitido | APIs nativas/stdlib | CI/macOS real, permissões |
| Docker | consulta a containers autorizados | API restrita por perfil | instância descartável, não socket global |
| Navegador | ação específica permitida | browser/API autorizado | fixtures e página de teste |
| APIs | endpoints permitidos por contrato | cliente tipado, rede allowlist | mock rotulado + integração real |
| Android | ações por app/SDK autorizado | adaptador com permissão explícita | emulador e dispositivo permitido |
| Servidor | job definido em alvo autorizado | gateway/runner restrito | VM de teste com escopo |
| Hardware | comando de dispositivo específico | adaptador/protocolo, interlocks | simulador, bancada física supervisionada |

Ordem: Windows/Linux read-only; escrita apenas dentro de sandbox; Mac após teste; demais plataformas independentes e marcadas indisponíveis até prova. Sem escalar privilégios nem contornar política do SO, sem execução remota arbitrária ou controle de máquinas não autorizadas.

### Catálogo R1 de referência (não implementado)

- `environment.describe`: relatório de plataforma, sem dados privados.
- `files.list`, `files.stat`, `files.hash`: leitura em raiz autorizada e sem path traversal.
- `files.read_text`: texto limitado dentro da raiz explicitamente permitida.
- `workspace.create_file`, `workspace.copy`: R2; sandbox próprio, sem substituir arquivos reais sem autorização.
- `tests.run_known`: R2; execução de receita de teste registrada, processo limitado, argumentos fechados.
- `program.invoke_capability`: pós-R2; pode chamar motor específico pelo contrato MOTRIZ/New API. Não é shell genérico.
- `repo.inspect_version`: somente leitura por provedor autorizado; ações de publicação separadas e gated.

Ações de segurança, contas, credenciais, comunicações externas, produção, publicação, destruição, pagamentos e instalação não fazem parte do MVP. Expansão deve ter consentimento apropriado, verificação independente, sandbox/rollback, limites e política local; o interpretador ou CAIN não podem transformar isso em autorização implícita.

## 5. Estados, idempotência e prova

accepted → validated → bound → leased → running → verifying → succeeded / failed / blocked / cancelled / uncertain. Envelopes com identidade por receptor, projeto, missão, tarefa e idempotency_key. Hash do comando e versão de capability persistidos; chave repetida com conteúdo divergente é rejeitada. Lease com fencing impede dois workers ativos; se efeito pode ter ocorrido, journal registra tentativa e reconcilia antes de repetir. Estado terminal de uma ação não equivale a conclusão da missão. Um recibo verifica saída e efeito declarado, não afirma que software inteiro funciona. Timeout não prova inexistência de efeito.

Segurança de arquivos: resolve caminhos por raiz de escopo, sem traversal, sem seguir symlink/junction fora da raiz; checagem pré e durante abertura onde possível; limite de bytes, entradas, tempo, CPU/memória; não ler segredos/config privada. Evitar comandos concatenados, shell arbitrário, argumentos não catalogados, scripts gerados a quente. Não usar conteúdo de resultado como ordens.

## 6. Dados, aprendizado e governança

SQLite separado do EXEGESE e ÍMPETO, WAL e transações. Artefatos locais e evidências privadas separados. Tabelas:

| Entidade | Campos principais |
|---|---|
| capability_catalog | capability_id, version, manifest_hash, input/output schema, verifier, predicate, state |
| environments | environment_id, os, arch, probe_hash, observed_at, expires_at |
| adapters | adapter_id, version, source_hash, supported_capabilities, approval_ref |
| executions | command_id, scope_ref, command_hash, adapter_version, state, timeout, created, ended |
| leases | command_id, owner, fencing, expires_at |
| idempotency | scope_ref, key, command_hash, execution_id, receipt_hash |
| events | event_id, execution_id, prev_hash, kind, payload_hash, time |
| evidence | evidence_id, execution_id, artifact_ref, hash, verifier_id, verified |
| receipts | receipt_id, command_id, result_hash, status, verified, created |
| experiences | episode_id, project_id, adapter_id, action_signature, environment_type, cost, outcome, proof_ref |
| learning_registry | model/policy_version, data_manifest, evaluation_receipt, promotion_state |

O núcleo aprende custo/compatibilidade e seleção de rotas com experiência verificada, não novas permissões. Primeiro política determinística e métricas; depois ranking/ML de adaptadores e recuperação por ambiente; treino neural próprio somente após holdout, comparação com baseline/controle não treinado e gate de segurança. CAIN pode sugerir receitas no MOTRIZ; materializa candidato em laboratório, não executa código arbitrário em produção. Isolamento por programa/projeto/receptor, sem fusão de bancos ou pesos. Resultados falhos não contam como experiências de sucesso.

## 7. Interfaces

API local autenticada /v1: GET /capabilities, /environments/current; POST /commands (command.schema.json); GET /commands/{id}; POST /commands/{id}/cancel; POST /commands/{id}/reconcile; GET /receipts/{id}; GET /health. Retornos tipados result.schema.json. Serviço em loopback, autenticação por token efêmero escopado e referencia segura de credenciais. CLI `executor capabilities`, `executor validate --command ...`, `executor execute --command ...` somente com escopo explícito. Sem endpoint de shell.

Studio: ambientes (capacidade por plataforma), catálogo (schemas, versões, provas), fila de execução (leasing e pause), laboratório de adaptadores (sandbox), recibos e auditoria (efitos/evidência), experiência por receptor, recursos, configuração e revisão. Design vidro escuro verde/teal, indicadores por estado real, tela de teste não confunde simulação com execução. Sem ativação escondida.

## 8. Organização e instalação prevista

```text
README.md / index.html / CHANGELOG.md / VERSION
documentos/
contratos/
programa/executor/{gateway,policy,catalog,binder,worker,verify,journal,recovery}
programa/adapters/{windows,linux,macos,api,docker,browser}
programa/studio/
testes/{unit,contract,platform,recovery,negative,e2e}
evidencias/
instaladores/
```

Python 3.11+ e SQLite para núcleo. UI local por WebView opcional; plataforma e dependências selecionadas por ensaio. Separar dados/credenciais do pacote, instalador único por plataforma suportada, backup e rollback; fonte, documentação, CI, screenshots reais e instaladores apenas após validação. Referências: [BIM agente](https://github.com/douglascorreacavasso/BIM---o-Jarvis/blob/main/PROGRAMA/bat/bim_agente.py) tem funções exploratórias e execução de tarefas isoladas; reaproveitar seletivamente após validar compatibilidade. [MOTRIZ](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores) define contratos de motores e banco de provas. Nenhuma integração ou adaptação executada nesta fase.

## Implementação parcial D1

Adaptador POSIX tem allowlist independente, raiz por descritor, leitura limitada, duplicação controlada por recibo persistente, verificação por duas observações e recusa de links.

Adaptador de leitura POSIX validado em Linux; Windows/macOS, outros tipos de sistemas, IPC autenticado, cancelamento robusto, efeitos de escrita e descoberta de adaptador pendentes.

```mermaid
flowchart TD
 A[Missão e critérios autorizados] --> B[ÍMPETO: fila persistente]
 B --> C[EXEGESE: comando tipado]
 C --> D[Executor: política local]
 D --> E{Ação permitida?}
 E -->|Sim| F[Leitura real e verificação]
 E -->|Não| G[Falha ou bloqueio]
 F --> H[Recibo e evidência]
 H --> I[ÍMPETO confere critério]
 G --> J[Marca incompleta]
 I --> K{Tarefas restantes?}
 J --> K
 K -->|Sim| B
 K -->|Não| L[Concluída ou incompleta]
```

Cada módulo grava SQLite próprio, sem fusão; callbacks locais e sem transporte externo autenticado.

## Implementação parcial D2

Terceira capacidade files.stat, catálogo filtrado pela política, confirmação dos predecessores com recibos locais, consulta de recibos sem executar e bloqueio da troca da chave de uma tarefa já registrada.

Adaptador POSIX com detecção de APIs requeridas; Linux testado, Windows/macOS/Android e demais adaptadores não implementados/testados. Futuro: adaptador Windows validado em laboratório e catálogo de descoberta autenticado.

```mermaid
flowchart TD
 A[Missão autorizada e critérios] --> B[ÍMPETO gera DAG e valida ciclos]
 B --> C[Lease e fila de tarefas prontas]
 C --> D[EXEGESE: interseção de catálogo e comando tipado]
 D --> E[Journal registra comando e tentativa]
 E --> F[Executor: política e predecessores]
 F --> G[Observação read-only e recibo SQLite]
 G --> H{Recibo recebido?}
 H -->|Sim| I[ÍMPETO verifica critério e evidência]
 H -->|Não| J[Consulta por chave e hash]
 J -->|Encontrado| I
 J -->|Ausente e orçamento| E
 J -->|Esgotado| K[Incerteza ou bloqueio]
 I --> L[Atualiza tarefa com token vigente]
 K --> L
 L --> M{Próxima tarefa pronta?}
 M -->|Sim| C
 M -->|Não| N[Concluída, incompleta ou cancelada]
```

Ver [perfil operacional](../contratos/PERFIL-D2.md) e [verificação](VERIFICACAO-D2.md).

## Implementação parcial D3

Contagem literal de ocorrências em UTF-8, evidência sem texto bruto, sonda de plataforma e verificação independente de nomes/candidatos derivados da listagem real.

Linux POSIX testado; sonda de Windows simulada recusa adaptador. Windows real requer implementação e ensaio de isolamento, ainda não há agente Windows.

```mermaid
flowchart TD
 A[Objetivo de busca e hash autorizado] --> B[ÍMPETO cria tarefa de descoberta]
 B --> C[EXEGESE interpreta listagem]
 C --> D[Executor observa raiz]
 D --> E[Confere recibo e nomes elegíveis]
 E --> F[Proposta opcional de ordenação]
 F --> G{Permutação válida?}
 G -->|Sim| H[Plano persistido]
 G -->|Não| I[Ordem determinística]
 I --> H
 H --> J[Executor confere candidato e hash]
 J --> K{Digest igual ao alvo?}
 K -->|Sim| L[Conclui e dispensa restantes]
 K -->|Não ou erro| M{Ainda há alternativa?}
 M -->|Sim| J
 M -->|Não| N[Incompleta sem falso sucesso]
```

[Perfil D3](../contratos/PERFIL-D3.md) · [Verificação D3](VERIFICACAO-D3.md) · [Portfólio](PORTFOLIO-D3.md).

## Implementação parcial D4

Worker local independente recebe apenas catálogo, execução e consulta de recibo via envelope; autorização vem da configuração local e vínculo persistido, não da mensagem recebida.

Operações POSIX read-only D3 preservadas; sem adaptador Windows homologado, sem servidor remoto, sem shell arbitrário, sem instalações ou escrita nos alvos.

```mermaid
flowchart TD
 M[Missão autorizada] --> I[ÍMPETO: DAG e journal]
 I --> R[Rank de experiência opcional]
 R -.-> P[Porta de proposta tipada]
 P -.-> R
 R --> X[Processo EXEGESE: JSON]
 X --> C[Comando correlacionado]
 C --> E[Processo Executor: política local]
 E --> L[Leitura e recibo independente]
 L --> I
 I --> V{Observação comprovada?}
 V -->|Sim| F[Feedback revalidado em SQLite separado]
 V -->|Não| A[Incerteza ou busca de alternativa]
 F --> R
 A --> I
```

[Perfil](../contratos/PERFIL-D4.md) · [Evidências](VERIFICACAO-D4.md).

## Implementação parcial D5

Busca textual autorizada com literal vinculado à política, consulta de recibo do seed e telemetria operacional própria, com ranking descritivo das capacidades autorizadas por observações revalidadas; worker permite banco opcional.

Ranking é recomendação, não substituição semântica nem alteração da política; não aumenta autorização nem instala adaptador. POSIX read-only; Windows não homologado.

```mermaid
flowchart TD
 A[Missão autorizada] --> I[ÍMPETO descobre e prioriza]
 I --> X[EXEGESE interpreta]
 X --> C{Ambíguo?}
 C -->|Sim| H[Alias ensinado e revalidado ou esclarecimento]
 C -->|Não| E[Comando tipado]
 H --> E
 E --> V[Executor política local e evidência]
 V --> T[Telemetria de capacidade]
 V --> R[Recibo para ÍMPETO]
 R --> L[Feedback por objetivo verificado]
 L --> I
```

[Documento Word com diagramas](ARQUITETURA-D5.docx) · [Perfil](../contratos/PERFIL-D5.md) · [Prova](VERIFICACAO-D5.md). A cada revisão de arquitetura, atualizar os fluxogramas e desenhos visuais no Word, não somente texto Mermaid.

## D6 — alterações de arquitetura

Quinta capacidade read-only files.line_count: UTF-8 estrito, contagem LF, duas observações compatíveis e autorização independente da meta dinâmica de linhas.

```mermaid
flowchart TD
    A[Missão e limites autorizados] --> B[Seed: listagem comprovada]
    B --> C[Pool ordenado persistido]
    C --> D[Ativar próxima onda sob lease]
    D --> X[EXEGESE traduz ação tipada]
    X --> E[Executor verifica política e observa duas vezes]
    E --> R[Recibo e evidência]
    R --> V{Critério comprovado?}
    V -->|Sim| F[Concluir e dispensar restantes]
    V -->|Não| W{Onda terminal e pool restante?}
    W -->|Sim| D
    W -->|Não| G[Continuar onda ou fechar incompleto]
    H[CAIN opt-in: sugestão validada] -.-> C
    L[Experiência comprovada] --> C
```


[Documento Word com desenhos D6](ARQUITETURA-D6.docx); fontes [componentes](diagramas/D6-componentes.dot) e [fluxo](diagramas/D6-fluxo.dot). [Perfil](../contratos/PERFIL-D6.md).

## D7 — mudanças de arquitetura

Sexta capacidade read-only files.word_count: separação por whitespace Unicode em UTF-8, comprovação por duas observações e recibos; plano de adaptação Windows ainda sem implementação homologada.

```mermaid
flowchart TD
 A[Comando tipado] --> B{Política e catálogo válidos?}
 B -->|Não| N[Recusar]
 B -->|Sim| C{Recibo histórico?}
 C -->|Sim| R[Retornar e deduplicar]
 C -->|Não| D[Observar UTF-8 duas vezes]
 D --> E{Evidência compatível?}
 E -->|Sim| F[Recibo com palavras bytes hash]
 E -->|Não| G[Recibo de falha]
 F --> T[Telemetria independente]
 G --> T
```

[Word](ARQUITETURA-D7.docx), fontes [componentes](diagramas/D7-componentes.dot), [fluxograma](diagramas/D7-fluxo.dot) e [perfil](../contratos/PERFIL-D7.md).

## D8 — mudanças de arquitetura

Sétima capacidade read-only files.text_stats, núcleo de métricas portátil e preflight sintático de nomes Windows fail-closed.

```mermaid
flowchart TD
 A[Comando tipado] --> B{Política e adaptador disponíveis?}
 B -->|Não| N[Recusar]
 B -->|Sim| C{Recibo existente?}
 C -->|Sim| R[Consultar histórico]
 C -->|Não| D[Leitura POSIX por descritor]
 D --> E[Núcleo portátil de métricas]
 E --> F{Duas observações iguais?}
 F -->|Sim| G[Recibo de métricas e hash]
 F -->|Não| H[Recibo de falha]
 G --> T[Telemetria]
 H --> T
 W[Preflight Windows: somente sintaxe] -.-> N
```

[Word](ARQUITETURA-D8.docx), fontes [componentes](diagramas/D8-componentes.dot), [fluxograma](diagramas/D8-fluxo.dot) e [perfil](../contratos/PERFIL-D8.md).

## D9 — mudanças de arquitetura

Sonda candidata Windows por handle relativo de raiz confiável, dupla observação, metadados e hash, isolada do catálogo de execução.

```mermaid
flowchart TD
 A[Handle raiz confiável + identidade] --> B{Nome e raiz válidos?}
 B -->|Não| N[Recusar]
 B -->|Sim| C[NtCreateFile relativo, somente leitura]
 C --> D{Arquivo regular sem reparse/hardlink?}
 D -->|Não| N
 D -->|Sim| E[Ler até 1 MiB e verificar antes/depois]
 E --> F[Reabrir e observar de novo]
 F --> G{Identidades e resultados iguais?}
 G -->|Não| N
 G -->|Sim| H[Dados de sonda, não recibo]
 H --> I[Gate Windows real pendente]
```

[Word](ARQUITETURA-D9.docx), fontes [componentes](diagramas/D9-componentes.dot), [fluxograma](diagramas/D9-fluxo.dot) e [perfil](../contratos/PERFIL-D9.md).

## D10 — mudanças de arquitetura

Perfil opt-in de autorização estática por critério e verificação independente do resultado; sonda Windows por missão candidata e isolada.

```mermaid
flowchart TD
 A[Missão local e comando tipado] --> B{Grant estático corresponde?}
 B -->|Não| N[Recusar sem I/O]
 B -->|Sim| C{Plataforma / perfil}
 C -->|POSIX estrito| D[Política e dependências verificadas]
 D --> E[Duas observações reais]
 E --> F{Critério satisfeito?}
 F -->|Sim| G[Recibo verificado]
 F -->|Não| H[Recibo de falha]
 C -->|Sonda Windows local| I[Handle autorizado, sem dependências/listagem]
 I --> J[Dados candidatos e critério; sem recibo]
```

[Word](ARQUITETURA-D10.docx), fontes [componentes](diagramas/D10-componentes.dot), [fluxograma](diagramas/D10-fluxo.dot) e [perfil](../contratos/PERFIL-D10.md).

## D11 — Laboratório POSIX de artefatos reversíveis

Executor Universal ganha sua primeira escrita real reversível, isolada de RPC: criação de texto exclusivamente em sandbox privada, vinculada à missão, com verificação e journal de recuperação.

A missão e aprovação fixam nome e hash. Prepared antecede criação exclusiva; fsync e verificação precedem created. Reversão só de artefato próprio após conferir identidade e conteúdo; estado incerto permanece bloqueado.

Journal SQLite fora da raiz vinculado à missão e inode/device. Criação O_EXCL/O_NOFOLLOW, raiz 0700 e arquivo 0600. Rollback_pending antes do unlink; verificação de hash e identidade. Repetição nunca sobrescreve.

**Limites:** API local opt-in, fora do catálogo e de receipts RPC. Não há proteção contra processo hostil com mesmo UID; verificação/unlink não atômicos. Sem Windows nativo ou escrita em arquivos pessoais.

[Word D11 com diagramas](ARQUITETURA-D11.docx) · [Componentes DOT](diagramas/D11-componentes.dot) · [Fluxograma DOT](diagramas/D11-fluxo.dot) · [Perfil](../contratos/PERFIL-D11.md)

## D12 — Reconciliação de operações interrompidas

O Executor preserva a identidade do artefato criado antes de gravar seus bytes. Em caso de interrupção, um operador autorizado pode reconciliar o journal sem reexecutar a criação ou eliminar arquivos automaticamente.

Observação verifica se o artefato está ausente, não comprovado, divergente ou íntegro. Com aprovação e confirmação de parada, atualiza apenas o journal: created se verificado, abandoned ou rolled_back se ausente. Divergências permanecem bloqueadas.

Device/inode próprios são persistidos após abertura exclusiva e antes de escrever. Hash, tamanho, tipo, dono e links são verificados; fsync antes de reclassificar. Rollback só mediante nova autorização D11. Raiz privada e journal externo mantidos.

**Limites:** Não repara conteúdo parcial, não escreve ou remove na reconciliação e não prova autoria de remoção por ausência. Confirmação externa de parada, raiz exclusiva; Windows nativo e RPC de escrita pendentes.

[Word D12 com diagramas](ARQUITETURA-D12.docx) · [Componentes DOT](diagramas/D12-componentes.dot) · [Fluxograma DOT](diagramas/D12-fluxo.dot) · [Perfil](../contratos/PERFIL-D12.md)

```mermaid
flowchart TD
 A[Estado incerto e autorização] --> B[Observar artefato]
 B --> C{Evidência?}
 C -->|verificado| D[fsync e created]
 C -->|ausente| E[fsync e abandoned ou rolled_back]
 C -->|não comprovado ou divergente| F[Manter bloqueio]
 D --> G[Sem recriar ou excluir]
 E --> G
 F --> G
```

## D13 — Rollback em grupo com prévia e interrupções reais

O Executor permite planejar a reversão de até 16 artefatos próprios. A prévia vinculada à missão e ordem bloqueia todos os itens se qualquer um estiver divergente. Após aprovação, o rollback é sequencial e revalidado a cada item.

A prévia verifica todos os artefatos e gera hash. O operador aprova a sequência exata; a execução recompõe o plano e revalida cada objeto. Se houver falha, interrompe a sequência e registra os resultados já concluídos e pendentes.

Journal D11/D12 preserva device/inode, hash e estados de cada artefato. Saída partial informa progresso; não é transação multi-arquivo. Após falha, reconciliação D12 autorizada e nova prévia, sem reexecução automática.

**Limites:** Rollback de grupo não é atômico; itens anteriores podem já ter sido removidos. Confirmação de parada externa e raiz privada exclusiva. Não protege de processo hostil do mesmo UID. Sem Windows nativo ou RPC de escrita.

[Word D13 com diagramas](ARQUITETURA-D13.docx) · [Componentes DOT](diagramas/D13-componentes.dot) · [Fluxograma DOT](diagramas/D13-fluxo.dot) · [Perfil](../contratos/PERFIL-D13.md)

```mermaid
flowchart TD
 A[Lista ordenada] --> B{Prévia elegível?}
 B -->|não| C[Recusar]
 B -->|sim| D[Aprovar plano]
 D --> K{Hash e prévia ainda válidos?}
 K -->|não| C
 K -->|sim| E{Item ainda válido?}
 E -->|não| F[Parar partial]
 E -->|sim| G[Rollback e verificar ausência]
 G --> H{Falha?}
 H -->|sim| F
 H -->|não| I{Restam itens?}
 I -->|sim| E
 I -->|não| J[completed]
```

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
