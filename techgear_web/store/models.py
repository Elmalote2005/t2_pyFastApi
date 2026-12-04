from django.db import models
from django.contrib.auth.hashers import make_password, check_password


class Usuario(models.Model):
    nombre = models.CharField(max_length=100)
    correo = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    es_admin = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    precio = models.FloatField()
    cantidad = models.IntegerField(default=0)
    categoria = models.CharField(max_length=50)
    imagen_url = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.nombre


class Pedido(models.Model):
    ESTADO_OPCIONES = [
        ("pendiente", "Pendiente"),
        ("enviado", "Enviado"),
        ("entregado", "Entregado"),
        ("cancelado", "Cancelado"),
    ]
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="pedidos", null=True, blank=True)
    nombre_cliente = models.CharField(max_length=100)
    correo_usuario = models.EmailField()
    direccion = models.CharField(max_length=255, blank=True, null=True)
    total = models.FloatField(default=0)
    estado = models.CharField(max_length=20, choices=ESTADO_OPCIONES, default="pendiente")
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pedido {self.id} - {self.nombre_cliente}"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="items")
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    nombre_producto = models.CharField(max_length=100)
    precio = models.FloatField()
    cantidad = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.cantidad}x {self.nombre_producto}"
    
    def subtotal(self):
        return self.precio * self.cantidad
