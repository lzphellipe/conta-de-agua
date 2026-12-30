# De-para

As correspondências marcadas como mapeadas estão explícitas no dicionário do
modelo novo. Onde o insumo não define um destino, não foi inferido um por
semelhança de nomes.

| Tabela legado | Coluna legado | Significado | Destino | Origem do destino | Transformação | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| AGU_FATURA | NR_LIGACAO | ligação da fatura | fatura.ligacao_id | `dicionario-novo.md:13` | igual | mapeado |
| AGU_FATURA | AA_MM_REF | referência da fatura | fatura.referencia | `dicionario-novo.md:14` | 202611 vira 2026-11 | mapeado |
| AGU_FATURA | DT_VENCIMENTO | vencimento da fatura | fatura.vencimento | `dicionario-novo.md:15` | igual | mapeado |
| AGU_FATURA | QT_CONSUMO | consumo da fatura | fatura.consumo_m3 | `dicionario-novo.md:16` | igual | mapeado |
| AGU_FATURA | IN_LEITURA | tipo da leitura (real/estimada) |  | DEC-012 | sem destino explícito; ver DEC-012 | sem-destino |
| AGU_FATURA | VL_AGUA | valor de água | fatura.valor_agua | `dicionario-novo.md:17` | igual | mapeado |
| AGU_FATURA | VL_ESGOTO | valor de esgoto | fatura.valor_esgoto | `dicionario-novo.md:18` | igual | mapeado |
| AGU_FATURA | VL_MULTA | valor da multa | fatura.valor_multa | `dicionario-novo.md:19` | igual | mapeado |
| AGU_FATURA | VL_JUROS | valor dos juros | fatura.valor_juros | `dicionario-novo.md:20` | igual | mapeado |
| AGU_FATURA | VL_TOTAL | valor total | fatura.valor_total | `dicionario-novo.md:21` | igual | mapeado |
| AGU_FATURA | CD_SITUACAO | situação da fatura | fatura.situacao | `dicionario-novo.md:22` | A = ABERTA, V = VENCIDA, P = PAGA | mapeado |
| AGU_LIGACAO | NR_ULT_LEITURA | última leitura registrada | ligacao.ultima_leitura | `dicionario-novo.md:11` | igual | mapeado |
| AGU_LIGACAO | DT_ULT_LEITURA | data da última leitura | ligacao.data_leitura | `dicionario-novo.md:12` | igual | mapeado |
| REG-REJEITO | * | registro de rejeição (programa, ligação, referência e mensagem) |  | DEC-013 | sem destino explícito; ver DEC-013 | sem-destino |
| AGU_LIGACAO | CD_SITUACAO | situação da ligação | ligacao.situacao | `dicionario-novo.md:9` | A = ATIVA, C = CORTADA, E = ENCERRADA | mapeado |
| AGU_FATURA | DT_PAGAMENTO | data do pagamento | fatura.data_pagamento | `dicionario-novo.md:23` | igual | mapeado |
| AGU_FATURA | VL_PAGO | valor pago | fatura.valor_pago | `dicionario-novo.md:24` | igual | mapeado |

## Decisões abertas por ausência de destino explícito

As decisões abaixo foram abertas formalmente em `decisoes.md`. Os insumos não
especificam as correspondências abaixo.

### DEC-012 — Destino do tipo de leitura

- **Pergunta:** O tipo `IN_LEITURA` (real/estimada) deve ser preservado no modelo novo?
- **Opções:** A) Não preservar esse dado. B) Definir/adicionar um destino para o tipo de leitura.
- **Recomendação:** Não escolher destino nem descartar o dado sem decisão do responsável; nenhum destino está especificado nos insumos.
- **Regras afetadas:** RN-AGUB010-008
- **Estado:** aberta

### DEC-013 — Destino dos registros de rejeição

- **Pergunta:** Onde devem ser preservados os campos gravados em `REG-REJEITO`?
- **Opções:** A) Não migrar os registros de rejeição. B) Definir uma estrutura de destino e o mapeamento dos campos.
- **Recomendação:** Não presumir tabela nem correspondências: os insumos de destino não definem estrutura para rejeições.
- **Regras afetadas:** RN-AGUB010-010, RN-AGUB040-003
- **Estado:** aberta

## Colunas NOT NULL do destino sem preenchimento legado mapeado

### DEC-014 — Geração de `fatura.id`

- **Pergunta:** Como gerar o identificador obrigatório de `fatura`, que não é preenchido por nenhuma coluna legada gravada?
- **Opções:** A) Definir uma geração de identificador no sistema novo. B) Revisar a necessidade/obrigatoriedade da coluna.
- **Recomendação:** Aguardar definição; o modelo não especifica estratégia de geração e não há origem legada explícita.
- **Estado:** aberta

### DEC-015 — Preenchimento de `fatura.canal_envio`

- **Pergunta:** Como preencher `fatura.canal_envio`, obrigatório e sem coluna legada gravada correspondente?
- **Opções:** A) Definir uma regra ou valor de preenchimento no sistema novo. B) Revisar a necessidade/obrigatoriedade da coluna.
- **Recomendação:** Aguardar definição; não há regra nem origem explícita nos insumos.
- **Estado:** aberta
