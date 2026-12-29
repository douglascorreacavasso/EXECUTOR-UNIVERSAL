# EXECUTOR UNIVERSAL — telas D14
Maquetes estáticas desktop, não interface implementada. Três áreas principais + painel lateral. [Word com documentação integral](ARQUITETURA-D14.docx).
## Navegação e cobertura
| Área | Cobertura |
|---|---|
| Ambiente e capacidades | Ambientes, catálogo, adaptadores, recursos/compatibilidade |
| Execuções e sandbox | Fila, execução, laboratório de adaptador e sandbox local |
| Recibos e recuperação | Recibos, auditoria, experiência, revisão e recuperação |
| Política e adaptadores | Configuração, revisão, recursos e laboratório |
## Ambiente e capacidades
Inspecionar a plataforma e o catálogo efetivamente disponível antes de permitir despacho.
![Maquete estática 1](diagramas/D14-tela-01.png)
- **Zonas:** Catálogo autorizado; Ambiente
- **Ações:** Consultar catálogo, Ver perfil. Proposta, não implementadas.
- **Fonte prevista:** platform_profile, catalog, binding; sondas Windows
- **Estados e exceções:** Sem adaptador: indisponível; não listar Windows como disponível; mostrar catálogo filtrado.
## Execuções e sandbox
Inspecionar entradas e execução read-only; separar sandbox autorizado do RPC.
![Maquete estática 2](diagramas/D14-tela-02.png)
- **Zonas:** Fila e validação; Detalhe do comando
- **Ações:** Ver pré-condições, Ver recibo. Proposta, não implementadas.
- **Fonte prevista:** Executor._check, _dependencies, execute; sandbox_artifacts API separada
- **Estados e exceções:** Sem política: recusar; sandbox não aparece como capacidade RPC; prazo excedido: falha/incerteza.
## Recibos e recuperação
Conferir recebimento, evidência, idempotência, histórico e reversão separada.
![Maquete estática 3](diagramas/D14-tela-03.png)
- **Zonas:** Histórico de recibos; Prova e recuperação
- **Ações:** Abrir evidência, Revisar recuperação. Proposta, não implementadas.
- **Fonte prevista:** receipts/lookup, OperationalExecutor, sandbox_artifacts
- **Estados e exceções:** Sem prova: incerto; divergência de hash impede rollback; exigir confirmação de parada.
## Política e adaptadores
Painel lateral: inspecionar política, raiz, limites e compatibilidade.
![Maquete estática 4](diagramas/D14-tela-04.png)
- **Zonas:** Contexto mantido; Configuração e revisão
- **Ações:** Cancelar, Revisar política. Proposta, não implementadas.
- **Fonte prevista:** core binding e static_grants, sandbox_artifacts e sondas
- **Estados e exceções:** Raiz alterada exige novo vínculo autorizado; não transformar confirmação visual em credencial.
