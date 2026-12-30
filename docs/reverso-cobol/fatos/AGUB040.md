# Fatos — AGUB040

- **Arquivo:** `cbl/AGUB040.cbl` (142 linhas, cobol)
- **sha256:** `41399e5eeaac4bf4608b80cea34d926440b09c4809be9eed0653854888eabbfd`

## Comandos SQL

### SQL-AGUB040-44 — COMMIT 
`cbl/AGUB040.cbl:44-44` em `0000-PRINCIPAL`

```sql
COMMIT
```

### SQL-AGUB040-58 — SELECT AGU_FATURA
`cbl/AGUB040.cbl:58-64` em `2000-TRATAR-PAGAMENTO`

```sql
SELECT CD_SITUACAO, VL_TOTAL INTO :FAT-SITUACAO, :FAT-VL-TOTAL FROM AGU.AGU_FATURA WHERE NR_LIGACAO = :FAT-LIGACAO AND AA_MM_REF = :FAT-REFERENCIA
```

### SQL-AGUB040-88 — UPDATE AGU_FATURA
`cbl/AGUB040.cbl:88-95` em `2100-BAIXAR`

```sql
UPDATE AGU.AGU_FATURA SET CD_SITUACAO = :FAT-SITUACAO, DT_PAGAMENTO = :FAT-DT-PAGAMENTO, VL_PAGO = :FAT-VL-PAGO WHERE NR_LIGACAO = :FAT-LIGACAO AND AA_MM_REF = :FAT-REFERENCIA
```

### SQL-AGUB040-104 — SELECT AGU_FATURA
`cbl/AGUB040.cbl:104-110` em `2200-RELIGAR`

```sql
SELECT COUNT(*) INTO :WS-QT-VENCIDAS FROM AGU.AGU_FATURA WHERE NR_LIGACAO = :FAT-LIGACAO AND CD_SITUACAO = 'V'
```

### SQL-AGUB040-116 — UPDATE AGU_LIGACAO
`cbl/AGUB040.cbl:116-121` em `2200-RELIGAR`

```sql
UPDATE AGU.AGU_LIGACAO SET CD_SITUACAO = 'A' WHERE NR_LIGACAO = :FAT-LIGACAO AND CD_SITUACAO = 'C'
```

### SQL-AGUB040-140 — ROLLBACK 
`cbl/AGUB040.cbl:140-140` em `9000-ABORTAR`

```sql
ROLLBACK
```

## Arquivos

| id | linhas | onde | conteúdo |
| --- | --- | --- | --- |
| ARQ-AGUB040-51 | 51-51 | 1000-LER | READ PAGTOS |
| ARQ-AGUB040-135 | 135-135 | 2900-REJEITAR | WRITE REG-REJEITO |

## Mensagens

| id | linhas | onde | conteúdo |
| --- | --- | --- | --- |
| MSG-AGUB040-39 | 39-39 | 0000-PRINCIPAL | ERRO NA ABERTURA DOS ARQUIVOS |
| MSG-AGUB040-67 | 67-67 | 2000-TRATAR-PAGAMENTO | FATURA NAO ENCONTRADA |
| MSG-AGUB040-70 | 70-70 | 2000-TRATAR-PAGAMENTO | ERRO AO LER FATURA |
| MSG-AGUB040-73 | 73-73 | 2000-TRATAR-PAGAMENTO | PAGAMENTO EM DUPLICIDADE |
| MSG-AGUB040-76 | 76-76 | 2000-TRATAR-PAGAMENTO | VALOR MENOR QUE O DEVIDO |
| MSG-AGUB040-97 | 97-97 | 2100-BAIXAR | ERRO AO BAIXAR FATURA |
| MSG-AGUB040-112 | 112-112 | 2200-RELIGAR | ERRO AO CONTAR FATURAS VENCIDAS |
| MSG-AGUB040-123 | 123-123 | 2200-RELIGAR | ERRO AO RELIGAR |

## Condições

| id | linhas | onde | conteúdo |
| --- | --- | --- | --- |
| COND-AGUB040-38 | 38-38 | 0000-PRINCIPAL | IF WS-STATUS-PAG NOT = '00' OR WS-STATUS-REJ NOT = '00' |
| COND-AGUB040-43 | 43-43 | 0000-PRINCIPAL | UNTIL WS-FIM-EOF = 'S' _(técnico: controle de laço)_ |
| COND-AGUB040-65 | 65-65 | 2000-TRATAR-PAGAMENTO | EVALUATE TRUE _(técnico: seletor; contam os WHEN)_ |
| COND-AGUB040-66 | 66-66 | 2000-TRATAR-PAGAMENTO | WHEN SQLCODE = 100 _(técnico: só testa retorno ou fim de leitura)_ |
| COND-AGUB040-69 | 69-69 | 2000-TRATAR-PAGAMENTO | WHEN SQLCODE NOT = 0 _(técnico: só testa retorno ou fim de leitura)_ |
| COND-AGUB040-72 | 72-72 | 2000-TRATAR-PAGAMENTO | WHEN FAT-SITUACAO = 'P' |
| COND-AGUB040-75 | 75-75 | 2000-TRATAR-PAGAMENTO | WHEN PAG-VALOR < FAT-VL-TOTAL |
| COND-AGUB040-78 | 78-78 | 2000-TRATAR-PAGAMENTO | WHEN OTHER |
| COND-AGUB040-96 | 96-96 | 2100-BAIXAR | IF SQLCODE NOT = 0 _(técnico: só testa retorno ou fim de leitura)_ |
| COND-AGUB040-111 | 111-111 | 2200-RELIGAR | IF SQLCODE NOT = 0 _(técnico: só testa retorno ou fim de leitura)_ |
| COND-AGUB040-115 | 115-115 | 2200-RELIGAR | IF WS-QT-VENCIDAS = 0 |
| COND-AGUB040-122 | 122-122 | 2200-RELIGAR | IF SQLCODE NOT = 0 AND SQLCODE NOT = 100 _(técnico: só testa retorno ou fim de leitura)_ |

## Contas

| id | linhas | onde | conteúdo |
| --- | --- | --- | --- |
| CALC-AGUB040-100 | 100-100 | 2100-BAIXAR | ADD 1 TO WS-BAIXADOS _(técnico: contador)_ |
| CALC-AGUB040-129 | 129-129 | 2900-REJEITAR | ADD 1 TO WS-REJEITADOS _(técnico: contador)_ |

## Valores fixos gravados pelo código

| id | linhas | onde | conteúdo |
| --- | --- | --- | --- |
| FIXO-AGUB040-52 | 52-52 | 1000-LER | WS-FIM-EOF WS-FIM-EOF = 'S' _(técnico: valor fixo em campo que não aparece num INSERT ou UPDATE; confira os que vão para arquivo)_ |
| FIXO-AGUB040-85 | 85-85 | 2100-BAIXAR | FAT-SITUACAO FAT-SITUACAO = 'P' |
| FIXO-AGUB040-131 | 131-131 | 2900-REJEITAR | REJ-PROGRAMA REJ-PROGRAMA = 'AGUB040' _(técnico: valor fixo em campo que não aparece num INSERT ou UPDATE; confira os que vão para arquivo)_ |
| FIXO-AGUB040-141 | 141-141 | 9000-ABORTAR | RETURN-CODE RETURN-CODE = 16 _(técnico: valor fixo em campo que não aparece num INSERT ou UPDATE; confira os que vão para arquivo)_ |

## Copybooks

| id | linhas | onde | conteúdo |
| --- | --- | --- | --- |
| COPY-AGUB040-18 | 18-18 | DATA-DIVISION | AGUPAGT |
| COPY-AGUB040-21 | 21-21 | DATA-DIVISION | AGUREJE |

