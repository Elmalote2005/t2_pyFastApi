import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from database import get_database
from exceptions import DatabaseError
from views import router as api_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="TechGear API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Conectar todos los endpoints desde views.py
app.include_router(api_router)

# Endpoint de verificación de salud
@app.get("/health")
def health_check():
    try:
        db = get_database()
        db.command("ping")
        return {"estado": "ok", "base_datos": "conectada"}
    except Exception as e:
        return {"estado": "error", "detalle": str(e)}

@app.exception_handler(DatabaseError)
async def database_error_handler(request: Request, exc: DatabaseError):
    logger.error("%s %s", exc, request.url.path)
    return JSONResponse(status_code=503, content={"detalle": str(exc)})

@app.exception_handler(PyMongoError)
async def pymongo_error_handler(request: Request, exc: PyMongoError):
    logger.error("Error en base de datos: %s", exc)
    return JSONResponse(status_code=503, content={"detalle": "Error en la base de datos"})
