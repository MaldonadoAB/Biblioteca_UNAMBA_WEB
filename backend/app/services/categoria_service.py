from django.core.exceptions import ValidationError
from django.db import transaction
from app.models import Categoria
from app.services.inventario_service import exigir_bibliotecario


@transaction.atomic
def guardar_categoria(datos, operador, pk=None):
    exigir_bibliotecario(operador)
    nombre = datos['nombre'].strip()
    if Categoria.objects.filter(nombre__iexact=nombre).exclude(pk=pk).exists():
        raise ValidationError('Ya existe una categoría con ese nombre.')
    categoria = Categoria.objects.select_for_update().get(pk=pk) if pk else Categoria()
    categoria.nombre, categoria.descripcion = nombre, datos.get('descripcion') or None
    categoria.save()
    return categoria


@transaction.atomic
def estado_categoria(pk, activo, operador):
    exigir_bibliotecario(operador)
    categoria = Categoria.objects.select_for_update().get(pk=pk)
    categoria.estado = activo
    categoria.save(update_fields=['estado'])
