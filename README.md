# Locadora Inteligente

Chat de demonstração em português para comparar propostas de locação. O catálogo
fictício contém oito grupos e as duas tarifas das referências fornecidas. O
modelo interpreta o cenário; o código Python calcula as diárias e os totais em
centavos, filtra pelo orçamento e não confirma disponibilidade nem reservas.

![Página inicial da Locadora Inteligente, com o chat e o catálogo de veículos](docs/pagina-principal.png)

O agente é um **Microsoft Foundry Hosted Agent**, com o protocolo Responses. O
servidor FastAPI entrega a página e chama o agente pelo Azure AI Projects SDK.
O agente usa o mesmo SDK para chamar o modelo. Ambos usam
`DefaultAzureCredential`; não há chaves no navegador.

## Executar o chat no Windows

Na raiz do projeto, em PowerShell, com Python 3.14 e Azure CLI instalados:

```powershell
py -3.14 -m venv .\src\locadora-inteligente\.venv
$python = ".\src\locadora-inteligente\.venv\Scripts\python.exe"
& $python -m pip install -r .\requirements.txt
Copy-Item .\.env.example .\.env  # pule se .env já existir
az login
& $python -m uvicorn web:app --host 127.0.0.1 --port 8000
```

Abra <http://127.0.0.1:8000>. Com `LOCAL_AGENT_BASE_URL` comentado, a página
chama o Hosted Agent configurado em `FOUNDRY_PROJECT_ENDPOINT` e
`FOUNDRY_AGENT_NAME`. A conta Azure usada localmente precisa de acesso para
invocar esse agente.

Para testar o processo do agente no computador, sem precisar publicar, execute
em outro terminal:

```powershell
$env:PYTHONNOUSERSITE = '1'
& .\src\locadora-inteligente\.venv\Scripts\python.exe .\src\locadora-inteligente\main.py
```

Descomente `LOCAL_AGENT_BASE_URL=http://127.0.0.1:8088` no `.env` e reinicie
o servidor web. Esse modo roda o agente localmente, mas continua chamando o
modelo Azure. `AZURE_MODEL_RESPONSES_ENDPOINT` é o endereço de inferência do
modelo, distinto do endpoint de projeto; `AZURE_AI_MODEL_DEPLOYMENT_NAME` é o
nome do deployment.

## Publicar o agente no Microsoft Foundry

O manifesto `azure.yaml` usa deploy por código e reaproveita o projeto e o
deployment existentes. Não é necessário Docker. Use azd 1.37 ou posterior, as
[extensões do Foundry](https://learn.microsoft.com/azure/foundry/agents/how-to/install-cli-foundry-extensions)
atualizadas e uma conta com permissão de publicação no projeto.

No ambiente azd selecionado, configure `AZURE_AI_PROJECT_ENDPOINT` e
`FOUNDRY_PROJECT_ENDPOINT` com o mesmo endpoint de projeto, e
`AZURE_AI_PROJECT_ID` com o ID ARM do projeto existente. Configure
também `AZURE_AI_MODEL_DEPLOYMENT_NAME` com o valor de `.env`, e
`AZURE_SUBSCRIPTION_ID`, `AZURE_TENANT_ID` e `AZURE_LOCATION` com os valores da
sua sessão Azure. Em seguida:

```powershell
azd deploy locadora-inteligente
azd ai agent show --output json
azd ai agent invoke "Simule o grupo AM por três diárias."
```

No Foundry, o agente chama o mesmo modelo pelo endpoint do projeto em vez de
usar diretamente o endpoint de conta de `.env`. Assim, o agente usa a
identidade gerenciada e o acesso de inferência do próprio projeto. Não é
necessário executar `azd provision` sobre o projeto existente.
A interface web é executada separadamente; o deploy no Foundry hospeda o agente,
não a página. Antes de expor a página fora de `localhost`, proteja o backend
com autenticação e limites de requisições.

## Alterar o logo

Os logos são ignorados pelo Git. Crie a pasta `static/logos` se ela não existir
e adicione um arquivo PNG, JPG ou WebP. Defina `BRAND_LOGO` com o nome do
arquivo (sem caminho) no `.env`, reinicie o servidor web e atualize a página.
Sem o logo configurado, o cabeçalho exibe o nome da aplicação.

Para mudar as tarifas fictícias ou modelos, edite
[`catalogo.json`](src/locadora-inteligente/catalogo.json), reinicie o servidor web e
publique uma nova versão do agente.

## Testes

```powershell
& .\src\locadora-inteligente\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Comunidade e licença

- [Como contribuir](CONTRIBUTING.md)
- [Código de Conduta](.github/CODE_OF_CONDUCT.md)
- [Política de Segurança](SECURITY.md)
- [Licença MIT](LICENSE.md)

A licença do projeto não concede direitos sobre marcas ou logos de terceiros.
