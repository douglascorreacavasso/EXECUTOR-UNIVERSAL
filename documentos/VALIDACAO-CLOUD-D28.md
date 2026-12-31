# D28 — gate portátil Executor Universal

Em 31/12/2026, na base 34aa0c3ab208afc69506f96478467e46c6148393, executaram-se 145/145 testes da bateria Executor em Python 3.12 Linux, incluindo 13 D28 doubles/parser. Também passaram contrato (3 schemas, 3 fixtures, 7 negativos, 3 hashes e correlação de IDs) e comparação exata dos quatro schemas e dois módulos compartilhados. Nova CI independente repete a bateria.

A CI portátil não substitui as provas Windows NTFS nativas existentes. Exercita apenas fixtures e mocks de backend; nenhum arquivo real do usuário, execução remota, ampliação de permissões ou instalação. O runtime e a autoridade permanecem inalterados. Não promover automaticamente.
