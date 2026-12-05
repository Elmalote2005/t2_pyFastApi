import requests
import os
from django.shortcuts import render, redirect
from django.contrib import messages

API_URL = os.getenv("API_URL", "https://t2-pyfastapi-kmt2.onrender.com")


def inicio(request):
    return render(request, "inicio.html")


def catalogo(request):
    try:
        resp = requests.get(f"{API_URL}/productos", timeout=30)
        if resp.status_code == 200:
            productos = resp.json()
        else:
            productos = []
    except Exception as e:
        print("Error en catalogo:", e)
        productos = []
    return render(request, "catalogo.html", {"productos": productos})


def login(request):
    if request.method == "POST":
        correo = request.POST.get("correo", "")
        password_form = request.POST.get("password", "")
        
        datos = {
            "correo": correo,
            "password": password_form
        }
        
        try:
            resp = requests.post(f"{API_URL}/login", json=datos, timeout=30)
            
            if resp.status_code == 200:
                try:
                    usuario = resp.json()
                except ValueError:
                    return render(request, "login.html", {
                        "error": "Respuesta inválida del servidor."
                    })
                request.session["nombre"] = usuario.get("nombre", "")
                request.session["correo"] = usuario.get("correo", "")
                request.session["es_admin"] = usuario.get("es_admin", False)
                request.session["token"] = usuario.get("access_token", "")
                
                if usuario.get("es_admin", False):
                    return redirect("panel_admin")
                else:
                    return redirect("inicio")
            else:
                return render(request, "login.html", {
                    "error": "Credenciales incorrectas. Verifica tus datos."
                })
        except Exception as e:
            print("Error de conexion login:", e)
            return render(request, "login.html", {
                "error": "No se pudo conectar con el servidor. Verifica tu conexion e intenta nuevamente."
            })
    
    return render(request, "login.html")


def registro(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre", "")
        correo = request.POST.get("correo", "")
        password_form = request.POST.get("password", "")
        
        datos = {
            "nombre": nombre,
            "correo": correo,
            "password": password_form
        }
        
        try:
            resp = requests.post(f"{API_URL}/registro", json=datos, timeout=30)
            
            if resp.status_code in (200, 201):
                messages.success(request, "Cuenta creada exitosamente. Inicia sesion.")
                return redirect("login")
            elif resp.status_code == 400:
                return render(request, "registro.html", {
                    "error": "Este correo ya esta registrado."
                })
            else:
                return render(request, "registro.html", {
                    "error": "No se pudo completar el registro. Intenta mas tarde."
                })
        except Exception as e:
            print("Error de conexion registro:", e)
            return render(request, "registro.html", {
                "error": "No se pudo conectar con el servidor. Verifica tu conexion e intenta nuevamente."
            })
    
    return render(request, "registro.html")


def cerrar_sesion(request):
    request.session.flush()
    messages.success(request, "Sesion cerrada correctamente")
    return redirect("inicio")


def panel_admin(request):
    if not request.session.get("es_admin", False):
        return redirect("inicio")
    
    try:
        headers = {}
        token = request.session.get("token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        
        resp = requests.get(f"{API_URL}/productos", headers=headers, timeout=20)
        if resp.status_code == 200:
            productos = resp.json()
        else:
            productos = []
    except Exception as e:
        print("Error en panel:", e)
        productos = []
    
    return render(request, "panel_admin.html", {
        "productos": productos
    })


def crear_producto(request):
    if not request.session.get("es_admin", False):
        return redirect("inicio")
    
    if request.method == "POST":
        datos = {
            "nombre": request.POST.get("nombre", ""),
            "descripcion": request.POST.get("descripcion", ""),
            "precio": float(request.POST.get("precio", 0)),
            "cantidad": int(request.POST.get("cantidad", 0)),
            "categoria": request.POST.get("categoria", ""),
            "imagen_url": request.POST.get("imagen_url", "")
        }
        
        token = request.session.get("token", "")
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            resp = requests.post(
                f"{API_URL}/productos",
                json=datos,
                headers=headers,
                timeout=30
            )
            if resp.status_code == 200:
                messages.success(request, "Producto creado exitosamente")
            else:
                messages.error(request, "No se pudo crear el producto")
        except Exception as e:
            print("Error crear producto:", e)
            messages.error(request, "Error de conexion al crear producto")
    
    return redirect("panel_admin")


def editar_producto(request, producto_id):
    if not request.session.get("es_admin", False):
        return redirect("inicio")
    
    if request.method == "POST":
        datos = {}
        nombre = request.POST.get("nombre", "")
        descripcion = request.POST.get("descripcion", "")
        precio = request.POST.get("precio")
        cantidad = request.POST.get("cantidad")
        categoria = request.POST.get("categoria", "")
        imagen_url = request.POST.get("imagen_url", "")
        
        if nombre:
            datos["nombre"] = nombre
        if descripcion:
            datos["descripcion"] = descripcion
        if precio:
            datos["precio"] = float(precio)
        if cantidad:
            datos["cantidad"] = int(cantidad)
        if categoria:
            datos["categoria"] = categoria
        if imagen_url:
            datos["imagen_url"] = imagen_url
        
        token = request.session.get("token", "")
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            resp = requests.put(
                f"{API_URL}/productos/{producto_id}",
                json=datos,
                headers=headers,
                timeout=30
            )
            if resp.status_code == 200:
                messages.success(request, "Producto actualizado correctamente")
            else:
                messages.error(request, "No se pudo actualizar el producto")
        except Exception as e:
            print("Error editar producto:", e)
            messages.error(request, "Error de conexion al actualizar")
    
    return redirect("panel_admin")


def eliminar_producto(request, producto_id):
    if not request.session.get("es_admin", False):
        return redirect("inicio")
    
    token = request.session.get("token", "")
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        resp = requests.delete(
            f"{API_URL}/productos/{producto_id}",
            headers=headers,
            timeout=30
        )
        if resp.status_code == 200:
            messages.success(request, "Producto eliminado correctamente")
        else:
            messages.error(request, "No se pudo eliminar")
    except Exception as e:
        print("Error eliminar producto:", e)
        messages.error(request, "Error de conexion")
    
    return redirect("panel_admin")


def ver_carrito(request):
    correo = request.session.get("correo", "")
    if not correo:
        return redirect("login")
    
    try:
        resp = requests.get(f"{API_URL}/carrito/{correo}", timeout=30)
        if resp.status_code == 200:
            carrito = resp.json()
        else:
            carrito = {"items": [], "total": 0}
    except Exception as e:
        print("Error ver carrito:", e)
        carrito = {"items": [], "total": 0}
    
    return render(request, "carrito.html", {"carrito": carrito})


def agregar_carrito(request):
    correo = request.session.get("correo", "")
    if not correo:
        return redirect("login")
    
    if request.method == "POST":
        producto_id = request.POST.get("producto_id")
        cantidad = int(request.POST.get("cantidad", 1))
        
        if not producto_id:
            messages.error(request, "Falta informacion del producto")
            return redirect("catalogo")
        
        try:
            resp = requests.post(
                f"{API_URL}/carrito/agregar",
                params={
                    "correo_usuario": correo,
                    "producto_id": producto_id,
                    "cantidad": cantidad
                },
                timeout=30
            )
            if resp.status_code == 200:
                messages.success(request, "Producto agregado al carrito")
            else:
                messages.error(request, "No se pudo agregar al carrito")
        except Exception as e:
            print("Error agregar carrito:", e)
            messages.error(request, "Error de conexion")
    
    return redirect("catalogo")


def eliminar_del_carrito(request, producto_id):
    correo = request.session.get("correo", "")
    if not correo:
        return redirect("login")
    
    try:
        resp = requests.post(
            f"{API_URL}/carrito/agregar",
            params={
                "correo_usuario": correo,
                "producto_id": producto_id,
                "cantidad": -1
            },
            timeout=30
        )
        messages.success(request, "Producto eliminado del carrito")
    except Exception as e:
        print("Error eliminar del carrito:", e)
        messages.error(request, "No se pudo eliminar")
    
    return redirect("ver_carrito")


def crear_pedido(request):
    correo = request.session.get("correo", "")
    if not correo:
        return redirect("login")
    
    try:
        resp = requests.post(
            f"{API_URL}/pedidos/confirmar",
            params={"correo_usuario": correo},
            timeout=30
        )
        if resp.status_code == 200:
            messages.success(request, "Pedido creado exitosamente")
        else:
            messages.error(request, "No se pudo crear el pedido")
    except Exception as e:
        print("Error crear pedido:", e)
        messages.error(request, "Error de conexion")
    
    return redirect("ver_carrito")


def ver_pedidos(request):
    if not request.session.get("es_admin", False):
        messages.warning(request, "No tienes permiso para ver esta pagina")
        return redirect("inicio")
    
    token = request.session.get("token", "")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    
    try:
        resp = requests.get(f"{API_URL}/pedidos", headers=headers, timeout=30)
        if resp.status_code == 200:
            pedidos = resp.json()
        else:
            pedidos = []
            messages.warning(request, "No se pudieron cargar los pedidos")
    except Exception as e:
        print("Error al cargar pedidos:", e)
        pedidos = []
        messages.error(request, "Error de conexion al cargar pedidos")
    
    return render(request, "pedidos_admin.html", {"pedidos": pedidos})
