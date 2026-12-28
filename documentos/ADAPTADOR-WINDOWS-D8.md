# Windows — preparação de adaptador D8

Continuação do [plano D7](ADAPTADOR-WINDOWS-D7.md). O núcleo de cálculo de texto e a pré-validação de nomes estão implementados e testados em Linux; I/O nativo/handles ainda não existe.

| Camada | D8 | Gate restante |
|---|---|---|
| Nome de candidato | safe_basename, preflight, rejeição sintática e colisões | Teste em nomes reais e política do volume |
| Métricas | núcleo text_metrics sem I/O, sete capacidades POSIX | Reutilizar bytes de handle Windows autorizado |
| Abertura e identidade | não implementadas | Identidade de volume/raiz, abertura segura, reparse, symlink, hardlinks |
| Recibo e replay | POSIX testado | ensaio Windows real antes de habilitar catálogo |

Preflight não consulta o sistema de arquivos nem habilita capacidade. Exemplo Python: `from executor_universal.windows_preflight import preflight; print(preflight(["RELATORIO.txt","NUL.txt"]))`. O primeiro nome passa sintaxe apenas; o segundo é rejeitado; adapter_available sempre False. Respeitar teto de 50 nomes e máximo de 256 caracteres por entrada. Colisão case-insensitive rejeita todas as variantes.

O futuro adaptador precisa resolver raiz e arquivo por handles, verificar identidade estável, rejeitar reparse points/hardlinks e objetos não regulares, UNC/ADS/dispositivos/traversal, observar duas vezes e manter política independente. Realizar testes negativos, troca de raiz e concorrência, crash e replay, sete capacidades e regressão Linux. Não usar fallback de caminho desprotegido. Manter seleção Windows fail-closed até homologação real.
