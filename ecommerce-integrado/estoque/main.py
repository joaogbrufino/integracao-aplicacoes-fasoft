import logging

from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel

app = FastAPI(
    title="Serviço de Estoque",
    description="Gerencia a disponibilidade de produtos no estoque",
    version="1.0.0",
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("estoque")

ESTOQUE = {"produto_A": 10, "produto_B": 5, "produto_C": 0}


class DisponibilidadeResponse(BaseModel):
    disponivel: bool
    estoque_atual: int


@app.get("/health")
def health():
    logger.info("Requisição recebida: GET /health")
    return {"status": "ok"}


@app.get(
    "/produtos/{produto_id}/disponibilidade",
    summary="Verifica disponibilidade de um produto",
    description="Retorna se existe estoque suficiente para a quantidade solicitada. "
    "A validação acontece de forma determinística no estoque em memória do serviço.",
    response_model=DisponibilidadeResponse,
    responses={
        200: {
            "description": "Disponibilidade verificada",
            "content": {
                "application/json": {
                    "examples": {
                        "disponivel": {
                            "summary": "Estoque suficiente",
                            "value": {"disponivel": True, "estoque_atual": 10},
                        },
                        "indisponivel": {
                            "summary": "Estoque insuficiente",
                            "value": {"disponivel": False, "estoque_atual": 0},
                        },
                    }
                }
            },
        },
        400: {
            "description": "Quantidade inválida",
            "content": {
                "application/json": {
                    "examples": {
                        "quantidade_invalida": {
                            "summary": "quantidade <= 0",
                            "value": {"detail": "quantidade deve ser > 0"},
                        }
                    }
                }
            },
        },
        404: {
            "description": "Produto não encontrado",
            "content": {
                "application/json": {
                    "examples": {
                        "produto_nao_encontrado": {
                            "summary": "produto_id inexistente",
                            "value": {"detail": "Produto não encontrado"},
                        }
                    }
                }
            },
        },
    },
)
def disponibilidade(
    request: Request,
    produto_id: str,
    quantidade: int = Query(..., description="Quantidade solicitada para reservar"),
):
    cliente = request.client.host if request.client else "-"
    logger.info(
        "Requisição recebida: %s %s cliente=%s produto_id=%s quantidade=%s",
        request.method,
        request.url.path,
        cliente,
        produto_id,
        quantidade,
    )

    if quantidade <= 0:
        logger.info(
            "Resultado: 400 Bad Request (quantidade invalida) produto_id=%s quantidade=%s",
            produto_id,
            quantidade,
        )
        raise HTTPException(status_code=400, detail="quantidade deve ser > 0")

    if produto_id not in ESTOQUE:
        logger.info("Resultado: 404 Not Found produto_id=%s", produto_id)
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    estoque_atual = ESTOQUE[produto_id]
    disponivel = estoque_atual >= quantidade

    logger.info(
        "Resultado: 200 OK produto_id=%s disponivel=%s estoque_atual=%s",
        produto_id,
        disponivel,
        estoque_atual,
    )

    return {"disponivel": disponivel, "estoque_atual": estoque_atual}


@app.get("/estoque/{sku}")
def obter_estoque_legacy(request: Request, sku: str):
    cliente = request.client.host if request.client else "-"
    logger.info(
        "Requisição recebida (legacy): %s %s cliente=%s sku=%s",
        request.method,
        request.url.path,
        cliente,
        sku,
    )

    if sku not in ESTOQUE:
        logger.info("Resultado legacy: 404 Not Found sku=%s", sku)
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    estoque_atual = ESTOQUE[sku]
    logger.info("Resultado legacy: 200 OK sku=%s estoque_atual=%s", sku, estoque_atual)
    return {"sku": sku, "quantidade": estoque_atual}
