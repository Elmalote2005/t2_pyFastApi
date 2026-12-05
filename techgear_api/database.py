import logging
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from pymongo.database import Database

if __name__ == "__main__":
    from exceptions import DatabaseConfigurationError, DatabaseConnectionError
else:
    try:
        from .exceptions import DatabaseConfigurationError, DatabaseConnectionError
    except ImportError:
        from exceptions import DatabaseConfigurationError, DatabaseConnectionError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 🎯 Directo y sin complicaciones
MONGO_URI = "mongodb+srv://techgear_user:h7S3p2YBjXhOPB5b@cluster0.bvjdyrp.mongodb.net/?retryWrites=true&w=majority"
MONGO_DB = "techgear_db"

_client = None
_db = None

def get_database() -> Database:
    global _client, _db
    
    if not MONGO_URI:
        raise DatabaseConfigurationError("MongoDB no está configurado")
    
    if _db is not None:
        return _db
    
    try:
        _client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=5000,
        )
        _client.admin.command("ping")
        logger.info("✅ Conectado a MongoDB")
        _db = _client[MONGO_DB]
        return _db
    except PyMongoError as e:
        logger.error(f"❌ Error de conexión: {e}")
        raise DatabaseConnectionError("No se pudo conectar a MongoDB") from e

def close_database():
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None
        logger.info("🔌 Conexión cerrada")
