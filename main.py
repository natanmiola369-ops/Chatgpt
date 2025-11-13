import os
import random
import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx

# 1. Configuração da FastAPI
app = FastAPI()

# 2. Configurar CORS
# Permite requisições de qualquer origem, o que é comum para APIs de proxy/serviços públicos.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Variáveis de Ambiente e Constantes
# Define a URL de destino ou um fallback
CHATAIBOT_URL = os.environ.get("CHATAIBOT_URL", "https://chataibot.ru/api/promo-chat/messages")
# Nome do desenvolvedor (pode ser usado em logs ou respostas)
DEVELOPER = os.environ.get("DEV_NAME", "El Impaciente")

# Lista de User-Agents para rotacionar, imitando diferentes navegadores
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, como Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, como Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, como Gecko) Chrome/91.0.4472.124 Safari/537.36"
]

# 4. Função para Obter Headers
def get_headers():
    """
    Gera um dicionário de headers, incluindo um User-Agent aleatório 
    e a correção na aspa de Accept-Language.
    """
    # Seleciona um User-Agent aleatoriamente
    user_agent = random.choice(USER_AGENTS)
    
    return {
        "Content-Type": "application/json",
        "Accept-Language": "en-US,en;q=0.9,pt-BR;q=0.8", # Correção e complemento
        "User-Agent": user_agent # Adicionando o User-Agent
    }

# 5. Endpoint Principal (Proxy)
@app.post("/message")
async def handle_message(request: Request):
    """
    Recebe a requisição, envia para a URL de destino (CHATAIBOT_URL) 
    e retorna a resposta.
    """
    
    # 5.1. Extrai o corpo da requisição do cliente
    try:
        request_body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400, 
            content={"detail": "Corpo da requisição inválido. Esperado JSON."}
        )

    # 5.2. Prepara as headers para a requisição de destino
    headers = get_headers()
    
    # 5.3. Faz a requisição de proxy de forma assíncrona
    # Usamos httpx.AsyncClient para melhor performance em ambientes assíncronos (FastAPI)
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # POST para a URL de destino com os headers e o corpo da requisição original
            response = await client.post(
                CHATAIBOT_URL, 
                json=request_body, 
                headers=headers
            )
            
            # 5.4. Retorna a resposta do servidor de destino
            # Preserva o status code e o corpo (JSON) da resposta original
            return JSONResponse(
                status_code=response.status_code,
                content=response.json()
            )

        except httpx.RequestError as e:
            # Trata erros de requisição (timeout, conexão, etc.)
            print(f"Erro de Requisição para {CHATAIBOT_URL}: {e}")
            return JSONResponse(
                status_code=503,
                content={"detail": f"Erro de comunicação com o serviço externo: {type(e).__name__}"}
            )
        except Exception as e:
            # Trata outros erros
            print(f"Erro inesperado: {e}")
            return JSONResponse(
                status_code=500,
                content={"detail": f"Erro interno do servidor: {type(e).__name__}"}
            )

# 6. Endpoint de Teste (Opcional, mas útil)
@app.get("/")
async def root():
    return {"message": f"Proxy service online. Developer: {DEVELOPER}"}
