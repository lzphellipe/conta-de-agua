# Índice de fatos

| programa | tipo | linhas | SQL | lê | grava | chama | erros | avisos |
| --- | --- | ---: | ---: | --- | --- | --- | ---: | ---: |
| [AGUB010](AGUB010.md) | cobol | 242 | 9 | AGU_FATURA, AGU_LIGACAO | AGU_FATURA, AGU_LIGACAO, REG-REJEITO | AGUS020 | 0 | 0 |
| [AGUB030](AGUB030.md) | cobol | 156 | 15 | AGU_FATURA, AGU_LIGACAO | AGU_FATURA, AGU_LIGACAO | AGUX900 | 0 | 0 |
| [AGUB040](AGUB040.md) | cobol | 142 | 8 | AGU_FATURA | AGU_FATURA, AGU_LIGACAO, REG-REJEITO |  | 0 | 0 |
| [AGUS020](AGUS020.md) | cobol | 63 | 0 |  |  |  | 0 | 0 |

## Chamados sem fonte no pacote

- `AGUX900`: AGUB030

## JCL

- `AGUDIA.jcl`: BAIXA=AGUB040, ENCARGOS=AGUB030
- `AGUMES.jcl`: FATURAR=AGUB010
