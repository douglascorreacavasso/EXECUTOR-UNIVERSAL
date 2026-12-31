# Aprendizado A13 — pré-validação de contrato no estado fictício

Prova sintética exclusivamente em memória, sem ações em dispositivos, acesso a interfaces reais, rede ou dados pessoais. Três schemas D0 de missão/comando/resultado foram verificados nos blobs próprios da árvore 20e52dff45fbaafe931d735436c6c9748a5d15a6. O Executor Universal documental não é um adaptador homologado.

23/23 testes, 1.000 combinações de estados inventados (86 transições de modelo e 914 bloqueios esperados, zero divergências), concorrência de 20 chamadas gerando apenas uma transição. Evidência fixture=true nunca equivale a permissão nem ação sobre sistemas reais.

Aprendizados de interoperabilidade:
- Validar não apenas JSON Schema, mas correspondência estrita de identidade, escopo, capacidade, estado e efeito.
- Separar pré-visualização e aprovação de qualquer ação; invalidar revisão se a observação sintética mudar. Não ampliar escopo por aproximação.
- Recibo deve declarar fixture, efeito e pós-condição; bloqueio não equivale a execução e não deve ser convertido em sucesso.
- Reentrada retorna recibo verificável e não repete efeito; conflitos não devem ser tratados como duplicata legítima.
- Não inferir autorização em capacidade ainda não registrada; cancelar ou abster se não houver condição de prova.

O laboratório não disponibiliza controle remoto/UIA nem executa comandos em sistema operacional. Não se publica o código candidato nesta nota; nenhum runtime foi modificado. Adoção futura exigiria autorização específica e testes de segurança independentes, fora deste escopo.
