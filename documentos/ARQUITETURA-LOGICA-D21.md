# EXECUTOR UNIVERSAL — arquitetura lógica D21

29/12/2026. Candidato `0.1.0-d21.candidate.1`.

Conectar a sonda de leitura Windows ao ciclo de execução já existente. WindowsExecutor usa o núcleo de recibos, dependências, orçamento e idempotência, mas só é escolhido por configuração local explícita. O padrão POSIX permanece idêntico.

## Decisões

| Regra | Decisão |
|---|---|
| Gate Windows | Aprovação local, plataforma nt, seis capacidades estáticas, nome simples seguro e identidade NTFS explícita. |
| Raiz e arquivo | CreateFileW abre a raiz; conferir caminho final, tipo de volume e identidade. NtCreateFile abre relativo ao handle; recusar nome divergente, reparse, offline, hardlink e arquivo >1 MiB. |
| Prova | Duas aberturas independentes coerentes; mesma lógica de critério, recibo e lookup. Vínculo distinto por perfil/raiz/criação; recibo de adaptador divergente recusado. |

## Fluxograma

![Fluxo D21](diagramas/D21-logica.png)

Fontes [DOT](diagramas/D21-logica.dot) e [Mermaid](diagramas/D21-logica.mmd).

## Escopo e evidência

O candidato exige Windows nativo, configuração local aprovada, raiz absoluta em disco fixo NTFS, identidade de volume/arquivo explícita, missão estática e somente leitura. Seis capacidades existentes (SHA-256, tamanho, ocorrências, linhas, palavras e estatísticas); oito critérios. Não inclui listagem, busca dinâmica, escrita, shell, rede ou aprendizado operacional Windows. O perfil padrão POSIX e seus vínculos históricos permanecem.

128/128 testes (116 anteriores + 12 novos). 412 testes locais: 397 regressões da D20 e 15 novos casos. Três verificações D0 de formato. Os testes do novo perfil usam doubles da API ou a recusa real em Linux; não comprovam a execução Win32.

| Componente | Cobertura |
|---|---|
| Núcleo | core.py: métodos de abertura/fechamento e observação verificada; IDs POSIX preservados. |
| Adaptador | windows_executor.py, windows_native.py, worker.py; windows_candidate apenas local. |
| Tela D14 | Ambiente e capacidades: mostrar candidato explícito e indisponibilidade; provas distinguem adaptador. |

Ensaio exemplos/windows_d21_lab.py --allow-native: bancada de fixtures temporárias com RPC real, oito critérios previstos, dependência, rejeição de caminho não concedido, hardlink, raiz divergente e replay/lookup. Executado neste host: exit 2, executed=false, homologated=false. Sondas D9/D10 continuam separadas.

Sem homologação nativa, nenhuma alegação de segurança absoluta, proteção contra adulteração arbitrária de SQLite ou prazo rígido durante chamadas síncronas. O banco candidato não aceita o vínculo POSIX. Telas D14 continuam maquetes; BIM/CAIN/Gerente e macOS não homologados. Sem merge, instalação, migração ou novo efeito.

Referências técnicas: [Microsoft — BY_HANDLE_FILE_INFORMATION](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/ns-fileapi-by_handle_file_information), [CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew), [NtCreateFile](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntcreatefile). O identificador de 64 bits não é suficiente em ReFS; restringir o candidato a NTFS.


## Evidência nativa — 29/12/2026

- [CI 52571641639](https://github.com/douglascorreacavasso/EXECUTOR-UNIVERSAL/actions/runs/52571641639): falha por divergência do caminho final da raiz temporária. Resolução do caminho físico da fixture antes da concessão explícita; regra do adaptador mantida.
- [CI 52571930105](https://github.com/douglascorreacavasso/EXECUTOR-UNIVERSAL/actions/runs/52571930105): falha na limpeza da fixture devido a conexão SQLite aberta. Fechamento explícito antes de remover a pasta.
- [CI 52572130049](https://github.com/douglascorreacavasso/EXECUTOR-UNIVERSAL/actions/runs/52572130049): **sucesso** em Windows real (runner GitHub, Python 3.12), commit `a85e14c82a462f5e814e0ca5f634722b221cd4f3`: executed=true, criteria=8, capabilities=6, receipts=8, hardlink_refused=true, replay_unchanged=true, root_mismatch_denied=true, homologated=false.

As duas correções limitaram-se ao script de bancada. A regressão local do Executor após os ajustes confirmou 128/128. A tríade completa ainda não foi executada nativamente no Windows; Windows de produção, GUI e BIM/CAIN/Gerente continuam não homologados. O próximo gate é a integração dos três componentes no Windows autorizado, sem novas capacidades.
