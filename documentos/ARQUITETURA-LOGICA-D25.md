# Executor Universal — Execução de missão originada no BIM

29/12/2026. Candidato 0.1.0-d25.candidate.1.

O motor recebe exclusivamente contratos tipados do EXEGESE, não a ficha de desenvolvimento nem seu caminho de destino. A execução usa o adaptador local selecionado explicitamente, delimitação de raiz e capacidade, efeitos read-only e recibo verificável. Na retomada, consulta recibos já persistidos sem repetir comando. O Executor não administra pedidos nem decide a próxima tarefa.

| Fronteira | Regra |
|---|---|
| Entrada | Contrato tipado e escopo autorizado. |
| Validação | Adaptador local, capacidade e domínio de caminhos. |
| Execução | Operações estáticas somente leitura; sem shell genérico. |
| Persistência | Recibo e evidência no journal do Executor. |
| Retomada | Consulta por identidade da tarefa; sem reexecutar resultado concluído. |

![Fluxo lógico](diagramas/D25-logica.png)

![Integração](diagramas/D25-integracao.png)

Código novo somente no ÍMPETO; EXEGESE e Executor permanecem com os motores D24 testados.

POSIX: três critérios, três traduções, três recibos, três reservas; pausa após o primeiro recibo, retomada na mesma ativação, arquivos intactos. Sete testes D25 aprovados. Regressão: 442/442 testes (ÍMPETO 205, EXEGESE 105, Executor 132). Windows D25: aprovado (CI 52609693908, job 162796436798; mesmos três recibos e retomada). Ensaio isolado com a função real montar_pedido e serialização Markdown do BIM fixadas por commit/blob. Modelo, normalização e descoberta de projeto isolados; nenhuma fila real, voz, Ollama, instalação ou homologação. O host confiável tem de associar explicitamente uma missão pré-aprovada ao pedido e confirmar a revisão completa. O identificador da fonte e o digest não autenticam um host remoto.

Código ÍMPETO: `925e56743ee5f111d5601b67322ca5e4f37d0c58`; EXEGESE: `094426ca3655367cee72494a88065dcf016b0f2d`; Executor: `54c5ef9072feaf7e4761273f2b8783a7662939cb`.

Fonte: [BIM---o-Jarvis, commit 4f1a9ecf01880a7489296923299df8bf523bdda8, PROGRAMA/bat/bim_gerente.py; blob 3ae2cbade7b3e74c9d047f85ba5614b1576fb03f.](https://github.com/douglascorreacavasso/BIM---o-Jarvis/blob/4f1a9ecf01880a7489296923299df8bf523bdda8/PROGRAMA/bat/bim_gerente.py). [CI Windows D25](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52609693908).
