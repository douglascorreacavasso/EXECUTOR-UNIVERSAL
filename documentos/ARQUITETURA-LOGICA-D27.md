# Executor Universal — Execução de alternativas autorizadas

29/12/2026. 0.1.0-d27.candidate.1.

O Executor recebe somente o contrato do EXEGESE. No perfil POSIX de busca, a dependência de listagem e o escopo limitam a contagem de linhas. O perfil Windows D21 ainda não suporta a busca dinâmica: recusar, não substituir silenciosamente.

O serviço D12 aceita CAIN somente mediante configuração local aprovada e imutável: porta em loopback, ID de instância, modelo e timeout. O perfil fica incluído na revisão D26. A primeira onda usa a ordenação determinística; depois de uma onda sem alvo, o ÍMPETO pode consultar o CAIN apenas se restarem pelo menos duas alternativas elegíveis. A resposta deve ser uma permutação exata dos índices, sem novos candidatos. O journal já existente registra a decisão e o hash da ordenação; recusa mantém a ordem anterior. Não há alteração de autorização, efeitos ou schemas.

| Fronteira | Regra |
|---|---|
| Entrada | Contrato tipado, missão e dependência de listagem. |
| Capacidade | POSIX D8 permite busca; Windows D21 não possui files.list. |
| Verificar | Raiz, política, dependência local, entrada e recibo anterior. |
| Executar | Leitura limitada e prova correlacionada; nenhuma escrita. |
| Devolver | Recibo existente ou novo ao ÍMPETO; nunca ao CAIN. |

![Fluxo lógico](diagramas/D27-logica.png)

![Integração](diagramas/D27-integracao.png)

Ensaio integrado Linux e Windows HTTP D27 aprovado: CI 52641888118. No Linux, cinco missões de fixture, 19 traduções, recibos e reservas: proposta válida 3, inválida/instância divergente/ocupado/desligado 4 cada. Pausa e retomada da primeira no mesmo evento, sem reexecução. Windows testou somente o HTTP real, aceitação e recusas, não missão dinâmica. O servidor CAIN v0.6.12 é real; somente o modelo Ollama foi simulado. Memória e arquivos de fixture intactos.

456/456 testes locais aprovados (219 ÍMPETO, 105 EXEGESE, 132 Executor); 14 focais aprovados três vezes após correção.

Contenção observada em status do Gerente após admissão (SQLite bloqueado): somente a observação é repetida por até cerca de 2 s; a conexão da carteira espera até 2 s por bloqueio transitório. BEGIN IMMEDIATE, leases, quotas e reservas não mudaram; nenhum reenvio de sinal. Diagnóstico D23 registra estados e motivos na bancada sem tolerar falhas.

D23 Windows falhou inicialmente em signal_pause_resume (52641887984); diagnóstico acrescentado e nova rodada 52646845207 aprovada. Após correção final, Windows D22 (52646992355), D23 (52646992293) e D26 (52646992302) aprovados, com cinco repetições da revogação. D25 (52646845261) aprovado na rodada intermediária. A causa específica da falha D23 anterior permanece não isolada.

O CAIN recebe nomes relativos elegíveis, hash e critério tipado de linhas; não conteúdo, caminhos absolutos, credenciais ou texto do usuário. O ID de instância é correlação local, não autenticação. Timeout HTTP de inatividade de até 20 s, não garantia de prazo total; prazo e lease da missão são revalidados antes da materialização. A sugestão não demonstra criatividade generalizada. O perfil Windows D21 não oferece listagem dinâmica / dependências; não há fallback automático. O bootstrap no BIM instalado, o Ollama real e a homologação permanecem pendentes.

Código D27 integrado: ÍMPETO `a2a6095c1b2bda136a4e82ecc745ef0219469e14`, EXEGESE `0363a2aa0741ff863a2ef3d8fb3c1b16cb58b0de`, Executor `a3692370192fcf86b0f421dc446fa1cacf390dee`, CAIN `98346ff39b085ac3a330559a832c376478271951`. Correção de contenção/testes: ÍMPETO `d8bdbe09bc0b23b3daebd35f0d58e588f8993804`. [CI D27](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52641888118).

D28: fechar a lacuna de listagem dinâmica e dependências no adaptador Windows nativo, sem relaxar identidade da raiz, vínculos e recibos; depois validar bootstrap do BIM e modelo real.
