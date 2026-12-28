# Preparação do adaptador Windows — especificação D7

O adaptador operacional atual é POSIX read-only. A detecção Windows não disponibiliza capacidades; não há código de execução Windows homologado. Este plano é uma especificação a implementar, não um manual já validado.

## Contrato do futuro adaptador

- Implementar uma interface de listagem e observação que mantenha os contratos mission/command/result v1.0.0, a política independente do Executor e os limites de cada comando.
- Vincular a raiz local autorizada por identidade estável de volume e arquivo/diretório, não apenas texto de caminho. Abrir e revalidar por handles, rejeitar links simbólicos, junctions, reparse points, hardlinks, objetos não regulares, caminhos UNC/ADS/dispositivos, traversal e nomes reservados. Nunca usar fallback de caminho desprotegido.
- Verificar a identidade do objeto antes/depois, conteúdo/metadata, limite de bytes e prazo. Dois resultados compatíveis antes de emitir recibo positivo. Reutilizar SQLite binding e idempotência apenas após ensaio real de identidade/isolamento.
- Inicialmente implementar as seis capacidades somente leitura (files.list, files.stat, files.sha256, files.text_count, files.line_count, files.word_count). Sem execução de PowerShell arbitrário, escrita ou escalonamento de privilégios.

## Gate de homologação

| Ensaio | Resultado obrigatório |
|---|---|
| Raiz, arquivo regular e Unicode | recibo verificável por capacidade |
| Junction, symlink, reparse e hardlink | rejeição sem leitura de alvo |
| Caminhos UNC, ADS, dispositivos, traversal | rejeição antes de efeito |
| Substituição entre verificação/abertura, troca da raiz | recusa e não conclusão |
| Arquivo acima do teto, alteração concorrente | falha verificável |
| Replay e crash após efeito | recibos únicos, sem falso sucesso |
| Revisão das seis capacidades e casos POSIX | regressões preservadas |

Ensaiar em Windows real autorizado, registrar versão/SO/sistema de arquivos e evidências, sem copiar dados privados e sem usar testes simulados como homologação. Manter sonda fail-closed enquanto o gate não estiver completo.
