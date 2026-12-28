# Windows D12 — bancada opt-in

`python exemplos/windows_d12_lab.py --allow-native` exige Windows real e aprovação explícita; executa duas sondas fixas D9/D10 em subprocessos com 120 s por ensaio, retorna estado por ensaio e homologated=False. No Linux, recusa antes de iniciar subprocesso. Não é adaptação nativa homologada; não executado em Windows. Não instala, não toca alvos pessoais, não habilita catálogo.


No laboratório Linux, comando retornou executed=false e exit code 2. Os dois testes de gate comprovaram recusa sem subprocesso. Nenhuma alegação de execução nativa.
