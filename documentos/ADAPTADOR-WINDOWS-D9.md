# Adaptador Windows D9 — sonda candidata, não homologada

O módulo `programa/executor_universal/windows_native.py` é uma sonda local isolada. NativeWindows falha fora de Windows. A API usa ctypes, NtCreateFile relativo a handle de diretório já autorizado, GetFileInformationByHandle, GetFileType, ReadFile e CloseHandle. O perfil de produção e o worker continuam oferecendo apenas POSIX; o catálogo Windows continua vazio.

## Ensaio e fronteiras

O handle raiz vem de configuração confiável no mesmo processo, não de texto/RPC; deve permanecer válido. Verifica identidade esperada de volume/arquivo, atributos de diretório sem reparse/offline, nome simples, abertura relativa de filho read-only sem seguir reparse, volume, links e tamanho. Fecha handles de filhos sempre, exige duas observações compatíveis. O chamador fecha o handle raiz. O prazo é cooperativo, não cancela syscall bloqueante. Não há prova de identidade global da raiz ou ancestrais, filesystem NTFS local, comportamento de rename/concorrência, listagem de diretórios, binding de missão ou recibo. Não usar em produção.

No Windows autorizado com Python 3.12, execute `python exemplos/windows_native_lab.py` em clone candidato. Cria pasta temporária e testa leitura, identidade errada, traversal, hardlink, symlink e recusa. Symlink exige permissão; se não puder criar, o ensaio não passou integralmente. Esta rodada não executou o script em Windows. Double local aprovado não comprova ABI, reparse real ou isolamento do sistema.

## Gate posterior

Verificar ABI 32/64 bits e funções, volume/identidade durável, root binding/ancestrais, NTFS local vs remoto, handles concorrentes, mudança de arquivo e reparse, timeouts e retomada. Só após testes reais e negativos, recibos idempotentes e autorização independente, considerar habilitar adaptador/catálogo. Sem escrita em alvos ou shell.

## Referências técnicas

- Microsoft Learn: [NtCreateFile (winternl.h)](https://learn.microsoft.com/pt-br/windows/win32/api/winternl/nf-winternl-ntcreatefile), abertura relativa e flags de criação.
- Microsoft Learn: [BY_HANDLE_FILE_INFORMATION](https://learn.microsoft.com/en-us/windows/win32/api/FileAPI/ns-fileapi-by_handle_file_information), atributos, volume, índice, links e tamanho.
