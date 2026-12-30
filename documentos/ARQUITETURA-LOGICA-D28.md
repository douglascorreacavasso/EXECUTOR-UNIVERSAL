# Executor Universal — Busca nativa NTFS com dependências

29/12/2026. 0.1.0-d28.candidate.1.

O novo WindowsDynamicExecutor usa o handle da raiz NTFS autorizada. A enumeração e cada leitura são verificadas em duas observações. O Executor não inventa metas; ele emite a prova que permite ao ÍMPETO continuar.

O perfil Windows dinâmico D28 é selecionado explicitamente em configuração local vinculada à missão e à identidade NTFS da raiz, com windows_candidate.profile = "dynamic-d28", approved = true e root_identity = [volume, índice]. O perfil D21 continua estático e não aceita missão dinâmica. Sem fallback automático e sem ampliação de efeitos: somente leitura, um critério de busca, files.list + capacidade correspondente (line_count, text_count ou sha256). O catálogo deriva da configuração local e não de instruções remotas.

Enumerar pelo handle da raiz já aberta usando GetFileInformationByHandleEx (classes 11/reinício e 10/continuação), parseando FILE_ID_BOTH_DIR_INFO e UTF-16LE com verificação de offsets. Limite total de 50 entradas, inclusive rejeitadas, exceto . e ... Excluir diretórios, reparse points, offline, nomes fora do perfil, colisões de caixa, arquivos maiores que 1 MiB e múltiplos vínculos. Abrir relativo ao handle e conferir volume, ID, atributos, tamanho, criação e modificação; duas enumerações equivalentes e raiz estável. Falha ou excesso não gera listagem parcial. Recibo de task-001 é pré-requisito local para candidatos por nome exato; cada leitura é verificada duas vezes e o recibo permanece idempotente.

| Fronteira | Regra |
|---|---|
| Perfil | D21 estático; D28 dinâmico, opt-in, vínculo SQLite próprio. |
| Listagem | Handle NTFS, duas enumerações, limite total 50; filtrar entradas inseguras. |
| Predecessor | Recibo task-001 local, correlacionado e de mesmo adaptador; nome exato. |
| Leitura | Abrir relativo ao handle, verificar identidade atual e ler até 1 MiB duas vezes. |
| Recibo | Consultar ou persistir resultado; nenhuma escrita nas fixtures. |

![Fluxo lógico](diagramas/D28-logica.png)

![Integração](diagramas/D28-integracao.png)

CI Executor Windows D28 52648846054: três buscas reais NTFS (linhas, literal, SHA-256), seis recibos com consulta e replay preservados; recusas antes do predecessor e para nomes não listados. Symlink realmente criado e excluído, hardlinks excluídos, excesso de entradas e identidade divergente recusados. D21 estático aprovado, oito recibos, também no CI 52648845944. Arquivos de fixture intactos.

469/469 testes locais aprovados: 219 ÍMPETO, 105 EXEGESE, 145 Executor (13 novos D28).

CI Windows integrado D28 52648998169: cinco missões concluídas, 19 traduções, 19 recibos e 19 reservas. Proposta válida: 3 etapas, demais: 4. Pausa/retomada sem nova ativação; servidor HTTP CAIN real, Ollama simulado.

CI regressão D27 52648997897 aprovado no Linux e no transporte Windows. D21 Windows também aprovado em 52648845944. D28 não altera lógica do ÍMPETO ou EXEGESE; estende a bancada integrada e perfil do Executor.

A listagem não é um snapshot atômico e não fixa a identidade de cada arquivo entre tarefas: os nomes comprovados são reabertos e revalidados na execução. Prazo cooperativo entre chamadas síncronas; não é cancelamento de I/O de kernel. Somente raiz única em disco fixo NTFS, nomes simples ASCII e leitura até 1 MiB, sem recursão, sem escrita, sem shell ou acesso a outro SO. Ollama real, bootstrap BIM instalado, macOS e homologação continuam pendentes.

Executor código candidato `0fbe170d9f2fbb1caa74537f67f2eae8294d8ae4`; ÍMPETO bancada `74e793251ca602edef0d67dc782e6d7572f05ee7`; EXEGESE contrato inalterado `85a42119e7726d812fea6f715109df05084db920`; CAIN inalterado `98346ff39b085ac3a330559a832c376478271951`. [CI Executor D28](https://github.com/douglascorreacavasso/EXECUTOR-UNIVERSAL/actions/runs/52648846054); [CI tríade D28](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52648998169); [CI D27 regressão](https://github.com/douglascorreacavasso/-MPETO/actions/runs/52648997897).

D29: validar provisionamento do host BIM e do CAIN com modelo Ollama real em ambiente local autorizado, mantendo as fronteiras da tríade e os perfis por capacidade. Não instalar nem ativar automaticamente.

Documentação da API: [Microsoft GetFileInformationByHandleEx](https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-getfileinformationbyhandleex) e [FILE_ID_BOTH_DIR_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_both_dir_info).
