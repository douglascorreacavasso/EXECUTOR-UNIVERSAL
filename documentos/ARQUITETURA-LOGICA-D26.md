# Executor Universal — Execução e devolução ao BIM

29/12/2026. Candidato 0.1.0-d26.candidate.1.

Executor Universal mantém os adaptadores nativos de leitura. Não recebe texto falado, credenciais ou a ficha do Gerente como comandos. A tarefa traduzida passa por verificação de escopo, capacidade e vínculo; o recibo persistido é devolvido ao ÍMPETO. Após uma pausa, a recuperação explícita mantém o mesmo evento e consulta provas existentes. O Gerente lê o estado dos journals, não deduz conclusão de uma confirmação.

| Fronteira | Regra |
|---|---|
| Entrada | Contrato tipado e autorizado, sem texto livre do BIM. |
| Verificação | Adaptador local, raiz, escopo, capacidade e efeito read-only. |
| Execução | Operação nativa; recibo e prova verificados. |
| Retomada | Lookup do recibo já persistido; não repetir tarefa concluída. |
| Saída | Recibo ao ÍMPETO, relatório ao Gerente; sem alterar fixture. |

![Fluxo lógico](diagramas/D26-logica.png)

![Integração](diagramas/D26-integracao.png)

448/448 testes locais (211 ÍMPETO, 105 EXEGESE, 132 Executor; seis novos). POSIX: confirmação real por texto no Gerente BIM candidato, três interpretações, três recibos, três reservas, pausa e retomada explícita sem reexecução, arquivos intactos. Cinco repetições D23 de revogação durante execução aprovadas. Windows D26: aprovado (CI 52623848815); cinco repetições D23 aprovadas. D22/D23/D25 Windows aprovadas nesta execução. A causa da falha D23 anterior não foi isolada.

Configuração local explícita; sessão fixa uma ficha e uma missão aprovada somente leitura. Não há seleção de missão por voz, autenticação do locutor, novo motor, instalação automática ou alteração da fila legada. A revisão completa retorna nos dados da conversa; não houve nova tela, teste de microfone ou ativação no PC do usuário.

Código testado: ÍMPETO `81e457b33e16555cd6af5d4b15b69847784cf64b`; BIM `cd13ac2ff1d264542b6c9f92df2fb2ae3e70a26b`; EXEGESE `5d1489bfecd0cce462cc25662de971194d08bbee`; Executor `2dd3ddf7a239d3dab62a7f2ad6c416fa671e4fbd`. [Candidato BIM](https://github.com/douglascorreacavasso/BIM---o-Jarvis/pull/3); [CI Windows D26](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52623848815).
