# Dicionário do modelo novo

De onde vem cada coluna de `modelo-novo.sql`. Sistema fictício.

| Coluna nova | Vem de | Conversão |
| --- | --- | --- |
| ligacao.id | AGU_LIGACAO.NR_LIGACAO | igual |
| ligacao.nome_cliente | AGU_LIGACAO.NM_CLIENTE | sem espaços no fim |
| ligacao.categoria | AGU_LIGACAO.CD_CATEGORIA | R = RESIDENCIAL, S = SOCIAL, C = COMERCIAL |
| ligacao.situacao | AGU_LIGACAO.CD_SITUACAO | A = ATIVA, C = CORTADA, E = ENCERRADA |
| ligacao.possui_esgoto | AGU_LIGACAO.IN_ESGOTO | S = verdadeiro, N = falso |
| ligacao.ultima_leitura | AGU_LIGACAO.NR_ULT_LEITURA | igual |
| ligacao.data_leitura | AGU_LIGACAO.DT_ULT_LEITURA | igual |
| fatura.ligacao_id | AGU_FATURA.NR_LIGACAO | igual |
| fatura.referencia | AGU_FATURA.AA_MM_REF | 202611 vira 2026-11 |
| fatura.vencimento | AGU_FATURA.DT_VENCIMENTO | igual |
| fatura.consumo_m3 | AGU_FATURA.QT_CONSUMO | igual |
| fatura.valor_agua | AGU_FATURA.VL_AGUA | igual |
| fatura.valor_esgoto | AGU_FATURA.VL_ESGOTO | igual |
| fatura.valor_multa | AGU_FATURA.VL_MULTA | igual |
| fatura.valor_juros | AGU_FATURA.VL_JUROS | igual |
| fatura.valor_total | AGU_FATURA.VL_TOTAL | igual |
| fatura.situacao | AGU_FATURA.CD_SITUACAO | A = ABERTA, V = VENCIDA, P = PAGA |
| fatura.data_pagamento | AGU_FATURA.DT_PAGAMENTO | igual |
| fatura.valor_pago | AGU_FATURA.VL_PAGO | igual |
