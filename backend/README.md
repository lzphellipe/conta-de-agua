# Conta de água — backend

Backend REST em Java 17 / Spring Boot 3.5.6. O schema é criado pelo Flyway;
H2 em memória é o profile padrão (`dev`) e `prod` usa PostgreSQL.

## Executar

```powershell
cd backend
$env:JAVA_HOME = "C:\caminho\para\jdk-17"
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
java -version
mvn spring-boot:run
mvn test
```

PostgreSQL local:

```powershell
$env:POSTGRES_PASSWORD = "senha-local"
docker compose up -d
$env:DB_URL = "jdbc:postgresql://localhost:5432/contaagua"
$env:DB_USERNAME = "contaagua"
$env:DB_PASSWORD = $env:POSTGRES_PASSWORD
$env:SPRING_PROFILES_ACTIVE = "prod"
mvn spring-boot:run
```

Credenciais devem ser fornecidas pelo ambiente/cofre; não há segredo versionado.
As tabelas são `ligacao`, `fatura` e `ordem_servico`; `nome_cliente` permanece atributo de
`ligacao`, pois cadastro de cliente está fora do escopo. `fatura.id` é UUID
gerado pelo JPA. `fatura.tipo_leitura` guarda se a leitura foi `REAL` ou
`ESTIMADA`. `fatura.canal_envio` guarda `CORREIO` ou `EMAIL`; a migração `V3`
marca como `CORREIO` as faturas que já existiam. O sistema só grava o canal: não
envia a conta nem guarda o e-mail do cliente.

A migração `V2` marca como `REAL` as faturas que já existiam, porque o tipo não
era guardado antes. A carga do legado precisa levar `AGU_FATURA.IN_LEITURA` para
`fatura.tipo_leitura` (`R` vira `REAL`, `E` vira `ESTIMADA`). Veja o
[ADR-001](../docs/correcao-java/ADR-001-tipo-de-leitura.md).

O cadastro/importação de `ligacao` continua fora do escopo e deve ser feito pelo
processo de carga de dados da aplicação.

## API

- `POST /api/tarifas/calcular` — cálculo sem persistência.
- `POST /api/faturas/processar` — lote de leituras e geração; corpo traz
  `referencia` (`yyyy-MM`), `vencimento`, `dataLeitura`, `leituras` e
  `quantidadeTrailer`. Sem a quantidade, o lote é gravado e devolve o código 8.
  `canalEnvio` (`CORREIO` ou `EMAIL`) vale para o lote inteiro; sem ele, `CORREIO`.
- `POST /api/encargos/processar` — encargos para a data informada.
- `POST /api/cortes/processar` — seleciona e marca ligações elegíveis.
- `POST /api/encargos-e-cortes/processar` — executa as duas operações na mesma
  transação, na ordem do batch legado.
- `POST /api/pagamentos/baixar` — baixa pagamentos e tenta religar a ligação.

Datas usam ISO-8601 (`yyyy-MM-dd`); categorias são `RESIDENCIAL`, `SOCIAL` ou
`COMERCIAL`. Rejeições funcionais são devolvidas no resultado do lote e não
são persistidas.

### Ordem diária

Rode `POST /api/pagamentos/baixar` antes de
`POST /api/encargos-e-cortes/processar`, como em `jcl/AGUDIA.jcl`. Na ordem
inversa, uma fatura já paga no banco pode receber encargos, e a ligação pode ser
cortada. A API não controla essa ordem: ela cabe a quem agenda as chamadas. Se a
baixa falhar, não rode encargos e cortes.

### Retorno do lote de faturas

`POST /api/faturas/processar` responde HTTP 200 nos três casos abaixo, e as
faturas válidas ficam gravadas em todos eles:

| `codigoRetorno` | `mensagemRetorno` | Quando |
| --- | --- | --- |
| 0 | `null` | `quantidadeTrailer` é igual ao total de leituras |
| 4 | `QUANTIDADE DIFERENTE DO TRAILER` | `quantidadeTrailer` é diferente do total |
| 8 | `ARQUIVO SEM TRAILER` | `quantidadeTrailer` não foi informada |

O total inclui as leituras rejeitadas. Com código 4 ou 8, confira a quantidade
na origem. Se faltaram leituras, envie só as que faltaram.

Cada item de `resultados` traz `tipoLeitura`: `ESTIMADA` para ocorrência
`IMPEDIDA`, `REAL` para `NORMAL` e `TROCA`, e `null` quando a leitura é rejeitada.

### Média e arredondamento

A média para leitura impedida usa só faturas com leitura `REAL`, desde
`referencia - 1 ano`, incluindo o limite e sem limite superior. A fração é
descartada: 15,5 vira 15. Se o resultado for zero, o consumo é 10.

A água da tarifa social, os juros e o total com encargos são cortados em duas
casas. Multa e esgoto usam HALF_UP. Veja o
[ADR-002](../docs/correcao-java/ADR-002-arredondamento-e-retorno-do-lote.md).

### Limites

As rotas REST recebem objetos JSON, não os arquivos físicos com registro de
80 bytes. `quantidadeTrailer` faz o papel da quantidade do trailer; regras de
abertura/READ do arquivo não pertencem ao transporte HTTP.

No lugar da rotina externa `AGUX900`, cada ligação cortada grava uma linha em
`ordem_servico`, com tipo `CORTE`, situação `PENDENTE` e a data de processamento,
na mesma transação do corte. Ainda não há rota para consultar ou concluir ordens,
e religar a ligação não cancela a ordem pendente. Falhas técnicas em um lote
transacional revertem as alterações do lote.
