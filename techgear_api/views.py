from fastapi import APIRouter, HTTPException, Header, Depends
from datetime import datetime, timedelta
from typing import Optional
import hashlib
import jwt
from bson import ObjectId
from .database import get_database
from .models import Producto, ProductoUpdate, Pedido, PedidoUpdate, Usuario, LoginData, RegistroData

SECRET_KEY = "clave_secreta_techgear_2026"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

router = APIRouter()

def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def crear_token(datos: dict, expira_en=ACCESS_TOKEN_EXPIRE_HOURS):
    payload = datos.copy()
    payload["exp"] = datetime.utcnow() + timedelta(hours=expira_en)
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verificar_token(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Falta encabezado de autorizacion")
    try:
        esquema, token = authorization.split(" ")
        if esquema.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Esquema de autorizacion invalido")
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="El token ha expirado")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token invalido")

def verificar_admin(usuario = Depends(verificar_token)):
    if not usuario.get("es_admin", False):
        raise HTTPException(status_code=403, detail="Se requieren permisos de administrador")
    return usuario

# Rutas publicas
@router.get("/")
def raiz():
    return {"mensaje": "API TechGear funcionando correctamente"}

@router.post("/registro")
def registro(usuario: RegistroData):
    db = get_database()
    usuarios_collection = db["usuarios"]
    
    if usuarios_collection.find_one({"correo": usuario.correo}):
        raise HTTPException(status_code=400, detail="El correo ya esta registrado")
    
    es_admin = (usuario.correo == "admin@techgear.com")
    
    nuevo_usuario = {
        "nombre": usuario.nombre,
        "correo": usuario.correo,
        "password": hash_pw(usuario.password),
        "es_admin": es_admin,
        "fecha_registro": datetime.utcnow().isoformat()
    }
    usuarios_collection.insert_one(nuevo_usuario)
    return {"mensaje": "Usuario registrado correctamente", "es_admin": es_admin}

@router.post("/login")
def login(datos: LoginData):
    db = get_database()
    usuarios_collection = db["usuarios"]
    
    usuario = usuarios_collection.find_one({"correo": datos.correo})
    if not usuario or usuario["password"] != hash_pw(datos.password):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    es_admin = usuario.get("es_admin", False)
    token = crear_token({
        "id": str(usuario["_id"]),
        "correo": usuario["correo"],
        "nombre": usuario["nombre"],
        "es_admin": es_admin
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "nombre": usuario["nombre"],
        "correo": usuario["correo"],
        "es_admin": es_admin
    }

# Productos - CRUD completo
@router.get("/productos")
def listar_productos(limit: int = 100):
    db = get_database()
    productos_collection = db["productos"]
    productos = []
    for p in productos_collection.find().limit(limit):
        p["id"] = str(p["_id"])
        del p["_id"]
        productos.append(p)
    return productos

@router.get("/productos/{producto_id}")
def obtener_producto(producto_id: str):
    db = get_database()
    productos_collection = db["productos"]
    try:
        producto = productos_collection.find_one({"_id": ObjectId(producto_id)})
    except:
        raise HTTPException(status_code=400, detail="ID de producto invalido")
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    producto["id"] = str(producto["_id"])
    del producto["_id"]
    return producto

@router.post("/productos")
def crear_producto(producto: Producto, usuario = Depends(verificar_admin)):
    db = get_database()
    productos_collection = db["productos"]
    nuevo = producto.model_dump()
    nuevo["creado_por"] = usuario["correo"]
    nuevo["fecha_creacion"] = datetime.utcnow().isoformat()
    productos_collection.insert_one(nuevo)
    return {"mensaje": "Producto creado correctamente", "producto": nuevo}

@router.put("/productos/{producto_id}")
def actualizar_producto(producto_id: str, datos: ProductoUpdate, usuario = Depends(verificar_admin)):
    db = get_database()
    productos_collection = db["productos"]
    
    campos_actualizar = {}
    if datos.nombre is not None:
        campos_actualizar["nombre"] = datos.nombre
    if datos.descripcion is not None:
        campos_actualizar["descripcion"] = datos.descripcion
    if datos.precio is not None:
        campos_actualizar["precio"] = datos.precio
    if datos.cantidad is not None:
        campos_actualizar["cantidad"] = datos.cantidad
    if datos.categoria is not None:
        campos_actualizar["categoria"] = datos.categoria
    if datos.imagen_url is not None:
        campos_actualizar["imagen_url"] = datos.imagen_url
    campos_actualizar["actualizado_por"] = usuario["correo"]
    campos_actualizar["fecha_actualizacion"] = datetime.utcnow().isoformat()
    
    if not campos_actualizar:
        raise HTTPException(status_code=400, detail="No hay campos para actualizar")
    
    try:
        resultado = productos_collection.update_one(
            {"_id": ObjectId(producto_id)},
            {"$set": campos_actualizar}
        )
    except:
        raise HTTPException(status_code=400, detail="ID de producto invalido")
    
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"mensaje": "Producto actualizado correctamente"}

@router.delete("/productos/{producto_id}")
def eliminar_producto(producto_id: str, usuario = Depends(verificar_admin)):
    db = get_database()
    productos_collection = db["productos"]
    try:
        resultado = productos_collection.delete_one({"_id": ObjectId(producto_id)})
    except:
        raise HTTPException(status_code=400, detail="ID de producto invalido")
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"mensaje": "Producto eliminado correctamente"}

# Carrito
@router.get("/carrito/{correo_usuario}")
def ver_carrito(correo_usuario: str):
    db = get_database()
    carrito_collection = db["carrito"]
    carrito = carrito_collection.find_one({"correo_usuario": correo_usuario}, {"_id": 0})
    return carrito if carrito else {"items": [], "total": 0}

@router.post("/carrito/agregar")
def agregar_al_carrito(correo_usuario: str, producto_id: str, cantidad: int = 1):
    db = get_database()
    productos_collection = db["productos"]
    carrito_collection = db["carrito"]
    
    try:
        producto = productos_collection.find_one({"_id": ObjectId(producto_id)})
    except:
        raise HTTPException(status_code=400, detail="ID de producto invalido")
    
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    carrito = carrito_collection.find_one({"correo_usuario": correo_usuario}) or {
        "correo_usuario": correo_usuario,
        "items": [],
        "total": 0
    }
    
    existe = False
    for i in carrito["items"]:
        if i["producto_id"] == producto_id:
            i["cantidad"] += cantidad
            existe = True
            break
    
    if not existe:
        carrito["items"].append({
            "producto_id": producto_id,
            "nombre_producto": producto["nombre"],
            "precio": producto["precio"],
            "imagen_url": producto.get("imagen_url"),
            "cantidad": cantidad
        })
    
    carrito["total"] = sum(i["precio"] * i["cantidad"] for i in carrito["items"])
    carrito_collection.update_one(
        {"correo_usuario": correo_usuario},
        {"$set": carrito},
        upsert=True
    )
    return {"mensaje": "Producto agregado al carrito correctamente", "carrito": carrito}

# Pedidos
@router.post("/pedidos/confirmar")
def confirmar_pedido(correo_usuario: str):
    db = get_database()
    carrito_collection = db["carrito"]
    pedidos_collection = db["pedidos"]
    productos_collection = db["productos"]
    
    carrito = carrito_collection.find_one({"correo_usuario": correo_usuario})
    if not carrito or not carrito.get("items"):
        raise HTTPException(status_code=400, detail="El carrito esta vacio")
    
    pedido = {
        "correo_usuario": correo_usuario,
        "items": carrito["items"],
        "total": carrito["total"],
        "fecha": datetime.utcnow().isoformat(),
        "estado": "pendiente"
    }
    resultado = pedidos_collection.insert_one(pedido)
    
    for item in carrito["items"]:
        productos_collection.update_one(
            {"nombre": item.get("nombre_producto")},
            {"$inc": {"cantidad": -item["cantidad"]}}
        )
    
    carrito_collection.delete_many({"correo_usuario": correo_usuario})
    return {
        "mensaje": "Pedido confirmado correctamente",
        "pedido_id": str(resultado.inserted_id),
        "total": carrito["total"]
    }

@router.get("/pedidos/{correo_usuario}")
def ver_pedidos_usuario(correo_usuario: str):
    db = get_database()
    pedidos_collection = db["pedidos"]
    pedidos = list(pedidos_collection.find(
        {"correo_usuario": correo_usuario},
        {"_id": 0}
    ).sort("fecha", -1))
    return pedidos

@router.get("/admin/pedidos")
def ver_todos_pedidos(usuario = Depends(verificar_admin)):
    db = get_database()
    pedidos_collection = db["pedidos"]
    pedidos = list(pedidos_collection.find({}, {"_id": 0}).sort("fecha", -1))
    return pedidos
