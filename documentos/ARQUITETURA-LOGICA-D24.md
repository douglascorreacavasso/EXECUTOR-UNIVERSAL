# Executor Universal — Console desktop de observação

29/12/2026. Candidato 0.1.0-d24.candidate.1.

O console abre apenas o adaptador configurado e um journal existente, em modo somente leitura. Consulta catálogo e recibos pelo comando canônico já emitido, usando a mesma verificação e o vínculo da raiz. Não executa nem restaura arquivos.

| Regra | Decisão |
|---|---|
| Abertura | read_only=True exige banco e vínculo existentes; não cria tabelas. |
| Catálogo | Adaptador nativo e configuração real; não selecionar fallback. |
| Lookup | Validação do comando, escopo, idempotência, dependências e prova pelo núcleo. |
| Bloqueio | execute é explicitamente recusado em modo de observação; DB mode=ro. |

![Fluxo D24](diagramas/D24-logica.png)

O módulo desktop.py separa o modelo consumido pela interface de Tk/ttk. desktop_ui.py usa fila e thread de trabalho para manter a janela responsiva; nenhuma regra de domínio reside no widget. A janela não inicia execução ao fechar; falhas limpam dados/controles correspondentes.

Perfis base POSIX e candidato Windows configurados; perfil com learning_db não suportado nesta estação. Nenhuma execução por UI, sandbox, rollback, telemetria ou alteração de política. Recibo verificado não comprova objetivo global.

Código testado: ÍMPETO `5678a8bb0504fdda1692e02977bdb0f49094c900`, EXEGESE `d856f22925ef8181c1c34f1fe995cf0f5c41fbc6`, Executor `48029f07d9440ed2e5b003162fe70581291bb62a`. [CI Windows D24](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52596980031), job 162752759977. [Regressão D23 Windows](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52596979792) aprovada; oito recibos no cenário de pausa/retomada e 15 no conjunto de quatro cenários. [Regressão D22](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52596979886) aprovada: 8 recibos, 10 ticks, recuperação por lookup.
