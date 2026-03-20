import logging
import os
import uuid

import httpx
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.responses import JSONResponse

app = FastAPI(
    title="Checkout API",
    description="Recebe e processa requisições de compra, integrando-se com o Serviço de Estoque",
    version="1.0.0",
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("checkout")


class PedidoItem(BaseModel):
    produto_id: str
    quantidade: int


class PedidoRequest(BaseModel):
    cliente: str
    itens: list[PedidoItem]


class PedidoCriadoResponse(BaseModel):
    pedido_id: str
    status: str
    mensagem: str


class EstoqueInsuficienteResponse(BaseModel):
    erro: str
    produto: str


class EstoqueIndisponivelResponse(BaseModel):
    erro: str


@app.get("/health")
def health():
    logger.info("Requisição recebida: GET /health")
    return {"status": "ok"}


@app.post(
    "/pedidos",
    status_code=201,
    summary="Cria pedidos verificando disponibilidade no Serviço de Estoque",
    description="Cria um pedido e valida, de forma síncrona, a disponibilidade de cada item junto ao Serviço de Estoque.",
    responses={
        201: {
            "model": PedidoCriadoResponse,
            "description": "Pedido criado com sucesso",
            "content": {
                "application/json": {
                    "examples": {
                        "sucesso": {
                            "summary": "Pedido criado",
                            "value": {
                                "pedido_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                                "status": "criado",
                                "mensagem": "Pedido criado com sucesso",
                            },
                        }
                    }
                }
            },
        },
        422: {
            "model": EstoqueInsuficienteResponse,
            "description": "Estoque insuficiente para um dos itens",
            "content": {
                "application/json": {
                    "examples": {
                        "insuficiente": {
                            "summary": "Estoque insuficiente",
                            "value": {
                                "erro": "Estoque insuficiente",
                                "produto": "produto_A",
                            },
                        }
                    }
                }
            },
        },
        503: {
            "model": EstoqueIndisponivelResponse,
            "description": "Serviço de estoque indisponível (erro de conexão)",
            "content": {
                "application/json": {
                    "examples": {
                        "indisponivel": {
                            "summary": "Falha ao contatar estoque",
                            "value": {"erro": "Serviço de estoque indisponível"},
                        }
                    }
                }
            },
        },
    },
)
def criar_pedido(pedido: PedidoRequest):
    base_url = os.getenv("ESTOQUE_BASE_URL", "http://estoque:8001").rstrip("/")

    logger.info(
        "Requisição recebida: POST /pedidos cliente=%s itens=%d",
        pedido.cliente,
        len(pedido.itens),
    )

    with httpx.Client(timeout=5.0) as client:
        for item in pedido.itens:
            logger.info(
                "Verificando disponibilidade produto_id=%s quantidade=%s",
                item.produto_id,
                item.quantidade,
            )

            try:
                resp = client.get(
                    f"{base_url}/produtos/{item.produto_id}/disponibilidade",
                    params={"quantidade": item.quantidade},
                )
            except httpx.RequestError as exc:
                logger.error(
                    "Falha ao contatar serviço de estoque: produto_id=%s erro=%s",
                    item.produto_id,
                    str(exc),
                )
                return JSONResponse(
                    status_code=503,
                    content={"erro": "Serviço de estoque indisponível"},
                )

            if resp.status_code != 200:
                logger.info(
                    "Estoque não confirmou disponibilidade (status=%s) produto_id=%s",
                    resp.status_code,
                    item.produto_id,
                )
                return JSONResponse(
                    status_code=422,
                    content={"erro": "Estoque insuficiente", "produto": item.produto_id},
                )

            data = resp.json()
            disponivel = bool(data.get("disponivel"))
            estoque_atual = data.get("estoque_atual")
            logger.info(
                "Resultado estoque produto_id=%s disponivel=%s estoque_atual=%s",
                item.produto_id,
                disponivel,
                estoque_atual,
            )

            if not disponivel:
                logger.info(
                    "Pedido não criado: estoque insuficiente produto_id=%s",
                    item.produto_id,
                )
                return JSONResponse(
                    status_code=422,
                    content={"erro": "Estoque insuficiente", "produto": item.produto_id},
                )

    pedido_id = str(uuid.uuid4())
    logger.info("Pedido %s criado com sucesso para o cliente %s", pedido_id, pedido.cliente)

    return {
        "pedido_id": pedido_id,
        "status": "criado",
        "mensagem": "Pedido criado com sucesso",
    }
