# Windows D10 — autorização estática de sonda

WindowsMissionProbe usa StaticGrants para validar missão local, ID, caminho, capacidade, parâmetros, escopo, versão, efeito e verificadores antes da sonda D9. A comparação de critério é independente do ÍMPETO. Não emite recibo, não aceita listagem ou dependências, não habilita worker ou catálogo Windows. O handle e identidade de raiz confiáveis vêm da configuração local. O double de API em Linux comprova apenas o fluxo lógico, nunca a FFI ou isolamento nativos.

## Ensaios opt-in em ambiente autorizado

- `python exemplos/windows_native_lab.py` (D9): raiz temporária, leitura, identidade, traversal, hardlinks, symlink; falha explícita se não houver permissão para criar symlink.
- `python exemplos/windows_mission_lab.py` (D10): raiz temporária, SHA-256 esperado autorizado e segundo caminho não autorizado recusado antes de leitura. Produz apenas confirmação local de ensaio, não recibo.

Nenhum foi executado no Windows nesta rodada. Não há binding persistente de raiz/ancestrais, catálogo, dependências, recibo nativo ou habilitação de escrita. Revisar testes Windows 32/64-bit, filesystem local, reparse e concorrência, identidade durável, timeout e transporte com autorização independente antes de promoção. Ver [D9](ADAPTADOR-WINDOWS-D9.md) e [perfil D10](../contratos/PERFIL-D10.md).
