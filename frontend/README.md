# Frontend — Conta de água

Interface Angular 22 standalone para os processamentos REST de leituras e
faturas, tarifas, encargos, cortes e pagamentos. Formulários reativos tipados e
control flow do Angular são usados nas telas.

## Requisitos

- Node.js 22.22.3 ou superior da linha 22 (ou versão compatível indicada pela
  Angular CLI).
- npm.
- Backend Spring Boot disponível em `http://localhost:8080`.

Neste workspace, a versão `22.23.2` do Node já está instalada via nvm-windows:

```powershell
nvm use 22.23.2
node --version
npm --version
```

## Executar

Na pasta `frontend`:

```powershell
npm ci
npm start
```

A interface fica em `http://localhost:4200`. O servidor de desenvolvimento usa
`proxy.conf.json` para encaminhar `/api` a `http://localhost:8080/api`. Inicie o
backend separadamente na pasta `backend`.

Em produção, configure o servidor que hospeda o frontend para encaminhar
`/api` ao backend; a aplicação usa caminhos relativos `/api`.

## Scripts

| Comando | Ação |
| --- | --- |
| `npm start` | Servidor de desenvolvimento com proxy da API |
| `npm run build` | Build de produção |
| `npm test` | Testes unitários uma vez |
| `npm run test:watch` | Testes unitários em modo watch |

## API

Os serviços tipados usam as rotas:

- `POST /api/faturas/processar`
- `POST /api/tarifas/calcular`
- `POST /api/encargos/processar`
- `POST /api/cortes/processar`
- `POST /api/pagamentos/baixar`

Os lotes de leituras e pagamentos permitem adicionar registros antes do envio.
Os resultados exibem os campos retornados pela API, incluindo contadores e
mensagens de rejeição quando fornecidas pelo backend.
