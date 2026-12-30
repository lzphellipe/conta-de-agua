# Perfil do projeto e leitores

## Perfil

`reconhecer` escreve uma proposta. Depois do aceite, guarde o perfil junto do projeto. Só `fonte` e `programas` são indispensáveis. Os caminhos partem da raiz do repositório.

| Campo | Para que serve |
| --- | --- |
| `fonte` | pasta do código, ou lista de pastas |
| `ignorar` | pastas e padrões que não entram, como `target` e `src/test` |
| `programas` | o que entra na rodada; aceita curinga em `--programas` |
| `esquemas` | DDL e scripts com as tabelas do legado |
| `dclgen`, `jcl` | pastas do mainframe, quando houver |
| `tabelas_tecnicas`, `paragrafos_tecnicos` | sessão, tela e controle: não exigem regra |
| `fatos_criticos` | tipos que exigem destino; reduzir tira garantia |
| `insumos_escopo`, `escopo_padrao`, `fora_do_escopo` | documentos e limites definidos pelo dono |
| `insumos_dados`, `ddl_destino` | o modelo novo; sem isso, o de-para vira decisão |
| `secoes_user_story`, `secoes_technical_spec`, `exige_fundacao`, `limite_linhas_historia` | formato das histórias |
| `termos_proibidos` | nome antigo e o nome certo |
| `somente_leitura` | pastas que não podem mudar |
| `requisitos`, `roteiro` | exigências conferidas por `conformidade` |
| `situacao`, `aprovacao_perfil` | `proposto` até a pessoa aceitar; o script registra quem aceitou |

Modelo: `exemplo.json`. Perfis do piloto multiagente anterior também são aceitos.
