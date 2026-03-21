<p align="center">
  <img src="https://www.unirv.edu.br/icones2023/logo_24.png" alt="Logo UniRV"/>
</p>

<h1 align="center">
 API de checkout integrada ao serviço de disponibilidade de produtos
</h1>

<p align="center">
	<img alt="GitHub code size in bytes" src="https://img.shields.io/github/languages/code-size/mewmewdevart/so_long?color=6272a4" />
	<img alt="Main language" src="https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white"/>
	<img alt="License" src="https://img.shields.io/github/license/mewmewdevart/so_long?color=6272a4"/>
  <img alt= "Github" src="https://img.shields.io/badge/github-repo-blue?logo=github"/>
</p>

# Visão Geral
Este projeto é uma prova de conceito (PoC) de um sistema de e-commerce baseado em arquitetura de microsserviços. Ele simula o fluxo de criação de um pedido, onde o serviço de **Checkout** se comunica de forma síncrona com o serviço de **Estoque** para validar a disponibilidade dos produtos antes de confirmar a compra.

##  Arquitetura e Comunicação
O ecossistema é composto por dois serviços conteinerizados que rodam em uma rede interna do Docker (`ecommerce-net`):

1.  **Serviço de Estoque (`estoque` - Porta 8001):** Atua como a fonte da verdade para o inventário de produtos. Mantém o estado em memória e responde a consultas de disponibilidade.
2.  **Serviço de Checkout (`checkout` - Porta 8000):** Recebe as intenções de compra dos clientes. Para cada item do pedido, realiza uma requisição HTTP `GET` para o serviço de Estoque para garantir que há unidades suficientes antes de aprovar o pedido.

## Tecnologias Utilizadas
* **Linguagem:** Python 3.11
* **Framework Web:** FastAPI
* **Servidor ASGI:** Uvicorn
* **Cliente HTTP:** HTTPX (para comunicação inter-serviços)
* **Infraestrutura:** Docker e Docker Compose

## Como Executar o Projeto

**Pré-requisitos:** Você precisa ter o [Docker](https://www.docker.com/) e o [Docker Compose](https://docs.docker.com/compose/) instalados na sua máquina.

1.  Clone o repositório.
2.  Navegue até o diretório raiz do projeto (onde está o arquivo `docker-compose.yml`).
3.  Execute o comando para construir e subir os containers:

```bash
docker-compose up --build
```

Os serviços estarão disponíveis nas seguintes URLs:
* **Checkout:** `http://localhost:8000`
* **Estoque:** `http://localhost:8001`

A documentação interativa (Swagger UI) gerada automaticamente pelo FastAPI pode ser acessada em:
* Swagger Checkout: `http://localhost:8000/docs`
* Swagger Estoque: `http://localhost:8001/docs`

## Documentação das APIs

### Serviço de Estoque (`:8001`)

Responsável por gerenciar a quantidade de itens. *Nota: Atualmente, o estoque é gerenciado em memória (hardcoded).*

* **`GET /health`**
    * Verifica o status de saúde do serviço.
* **`GET /produtos/{produto_id}/disponibilidade`**
    * Verifica se há estoque suficiente de um produto para uma determinada quantidade.
    * **Query Params:** `quantidade` (int, obrigatório, > 0)
    * **Respostas:**
        * `200 OK`: Retorna `{"disponivel": true/false, "estoque_atual": int}`.
        * `400 Bad Request`: Se a quantidade for menor ou igual a zero.
        * `404 Not Found`: Se o `produto_id` não existir no banco de dados.
* **`GET /estoque/{sku}` (Legacy)**
    * Endpoint legado para consultar a quantidade absoluta de um produto.

### Serviço de Checkout (`:8000`)

Responsável por orquestrar a criação de novos pedidos.

* **`GET /health`**
    * Verifica o status de saúde do serviço.
* **`POST /pedidos`**
    * Cria um novo pedido após validar o estoque de todos os itens.
    * **Body (JSON):**
        ```json
        {
          "cliente": "Nome do Cliente",
          "itens": [
            { "produto_id": "produto_A", "quantidade": 1 }
          ]
        }
        ```
    * **Respostas:**
        * `201 Created`: Pedido criado com sucesso (retorna o UUID do pedido).
        * `422 Unprocessable Entity`: Se algum produto tiver estoque insuficiente ou não for encontrado.
        * `503 Service Unavailable`: Se o serviço de Estoque estiver fora do ar ou apresentar timeout de conexão.

##  Tratamento de Erros e Resiliência

O serviço de Checkout implementa tratamento básico de falhas de rede ao se comunicar com o Estoque. Ele utiliza um `timeout=5.0` no cliente `httpx` e captura exceções `httpx.RequestError`. Caso o Estoque demore a responder ou esteja indisponível, o Checkout aborta o pedido graciosamente com um erro `503`, evitando que o processamento trave indefinidamente.
