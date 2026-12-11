import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from azure.ai.projects.aio import AIProjectClient
from azure.core.exceptions import ClientAuthenticationError
from azure.identity.aio import DefaultAzureCredential
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import AsyncOpenAI, OpenAIError
from openai.types.responses import ResponseInputParam
from pydantic import BaseModel, Field, StringConstraints

BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"
CATALOGO = json.loads((BASE / "src" / "locadora-inteligente" / "catalogo.json").read_text(encoding="utf-8"))
load_dotenv(BASE / ".env")
logger = logging.getLogger(__name__)

Pergunta = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1600)]
Resposta = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Turno(BaseModel):
    pergunta: Pergunta
    resposta: Resposta


class Mensagem(BaseModel):
    pergunta: Pergunta
    historico: Annotated[list[Turno], Field(max_length=8)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    local = os.environ.get("LOCAL_AGENT_BASE_URL")
    if local:
        parsed = urlsplit(local)
        if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("LOCAL_AGENT_BASE_URL deve apontar para um servidor HTTP local.")
        async with AsyncOpenAI(base_url=local, api_key="local", timeout=105, max_retries=0) as client:
            app.state.client = client
            yield
    else:
        endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"].rstrip("/")
        agente = os.environ["FOUNDRY_AGENT_NAME"]
        async with (
            DefaultAzureCredential() as credential,
            AIProjectClient(endpoint=endpoint, credential=credential) as projeto,
            projeto.get_openai_client(
                base_url=f"{endpoint}/agents/{agente}/endpoint/protocols/openai/",
                default_query={"api-version": "v1"},
                timeout=105,
                max_retries=0,
            ) as client,
        ):
            app.state.client = client
            yield


app = FastAPI(title="Locadora Inteligente", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/marca/logo", include_in_schema=False)
async def logo():
    nome = os.environ.get("BRAND_LOGO", "unidas-frotas.png")
    caminho = STATIC / "logos" / nome
    if (
        nome != Path(nome).name
        or caminho.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}
        or not caminho.is_file()
    ):
        logger.error("BRAND_LOGO inválido ou inexistente em static/logos.")
        raise HTTPException(404, "Logo configurado não encontrado.")
    return FileResponse(caminho, headers={"Cache-Control": "no-cache"})


@app.get("/api/catalogo")
async def catalogo():
    return CATALOGO


@app.post("/api/chat")
async def conversar(mensagem: Mensagem, request: Request) -> dict[Literal["resposta"], str]:
    input_items: ResponseInputParam = []
    for turno in mensagem.historico:
        input_items.extend((
            {"role": "user", "content": turno.pergunta},
            {"role": "assistant", "content": turno.resposta},
        ))
    input_items.append({"role": "user", "content": mensagem.pergunta})
    client: AsyncOpenAI = request.app.state.client
    try:
        resposta = await client.responses.create(input=input_items, store=False)
    except (OpenAIError, ClientAuthenticationError) as exc:
        logger.error("Falha ao consultar Hosted Agent: %s (%s)", type(exc).__name__, getattr(exc, "status_code", None))
        raise HTTPException(502, "Não foi possível consultar o agente. Tente novamente em instantes.") from exc
    if not resposta.output_text or resposta.status in {"failed", "incomplete", "cancelled"}:
        logger.error("Hosted Agent não entregou texto completo: status=%s", resposta.status)
        raise HTTPException(502, "O agente não retornou uma resposta completa. Tente novamente.")
    return {"resposta": resposta.output_text}
