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
As tabelas são `ligacao` e `fatura`; `nome_cliente` permanece atributo de
`ligacao`, pois cadastro de cliente está fora do escopo. `fatura.id` é UUID
gerado pelo JPA. `canal_envio` e o tipo real/estimado não foram adicionados:
não há destino aprovado no de-para.
O cadastro/importação de `ligacao` continua fora do escopo e deve ser feito pelo
processo de carga de dados da aplicação.

## API

- `POST /api/tarifas/calcular` — cálculo sem persistência.
- `POST /api/faturas/processar` — lote de leituras e geração; corpo traz
  `referencia` (`yyyy-MM`), `vencimento`, `dataLeitura`, `leituras` e, se
  disponível, `quantidadeTrailer`.
- `POST /api/encargos/processar` — encargos para a data informada.
- `POST /api/cortes/processar` — seleciona e marca ligações elegíveis.
- `POST /api/encargos-e-cortes/processar` — executa as duas operações na mesma
  transação, na ordem do batch legado.
- `POST /api/pagamentos/baixar` — baixa pagamentos e tenta religar a ligação.

Datas usam ISO-8601 (`yyyy-MM-dd`); categorias são `RESIDENCIAL`, `SOCIAL` ou
`COMERCIAL`. Rejeições funcionais são devolvidas no resultado do lote e não
são persistidas. A média estimada usa faturas desde `referencia - 1 ano`,
incluindo o limite e sem limite superior. Como o tipo de leitura não tem
destino, a implementação não consegue filtrar somente leituras reais e usa
todo o histórico disponível; essa divergência do critério legado fica explícita
até existir destino aprovado. A média fracionária é convertida para inteiro
com arredondamento HALF_UP. Para juros e total, a implementação Java trunca em
duas casas; multa e percentual de esgoto usam HALF_UP.

As rotas REST recebem objetos JSON, não os arquivos físicos com registro de
80 bytes. `quantidadeTrailer` permite informar e conferir a contagem quando
aplicável; regras de abertura/READ do arquivo não pertencem ao transporte HTTP.

A rotina externa `AGUX900` não está disponível nem faz parte do escopo: o
processamento de cortes altera `ligacao.situacao`, mas não simula ordem de
serviço. Falhas técnicas em um lote transacional revertem as alterações do lote.
