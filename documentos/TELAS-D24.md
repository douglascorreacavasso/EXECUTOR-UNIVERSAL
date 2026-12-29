# Executor Universal — telas operacionais D24

Suplemento das maquetes D14, usando Tkinter/ttk, cores existentes e três abas. Diagrama de navegação implementada (não captura).

![Mapa das telas](diagramas/D24-telas.png)

| Área | Dados | Ações ligadas |
|---|---|---|
| Ambiente e capacidades | Adaptador, versão, catálogo autorizado e perfil | Consultar catálogo |
| Execuções e comando | Entrada JSON de comando já emitido; não executa | Consultar recibo (lookup) |
| Recibos e recuperação | Resultado, evidência, verificação ou ausência | Consultar; recuperação no host |

## Abrir

Com Python, dependências de testes e Tk instalados, PYTHONPATH apontado para programa, fornecer configuração/journal já preparado pelo host:

```powershell
python -m executor_universal.desktop --config CAMINHO_CONFIG_EXECUTOR_JSON
```

Perfis base POSIX e candidato Windows configurados; perfil com learning_db não suportado nesta estação. Nenhuma execução por UI, sandbox, rollback, telemetria ou alteração de política. Recibo verificado não comprova objetivo global.

As áreas D14 que não aparecem como ações ligadas continuam planejamento. A aprovação do candidato não é instalação nem homologação do layout ou acessibilidade.
