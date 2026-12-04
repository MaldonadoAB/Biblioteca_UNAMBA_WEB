"""Modelos de las tablas de negocio existentes; Django no administra su esquema."""

from .escuela_profesional import EscuelaProfesional
from .usuario import Usuario
from .categoria import Categoria
from .libro import Libro
from .libro_recomendado import LibroRecomendado
from .libro_escuela_profesional import LibroEscuelaProfesional
from .ejemplar import Ejemplar
from .reserva import Reserva
from .prestamo import Prestamo
from .devolucion import Devolucion
from .validacion_facial import ValidacionFacial
from .movimiento_inventario import MovimientoInventario

__all__ = ['EscuelaProfesional', 'Usuario', 'Categoria', 'Libro', 'LibroRecomendado', 'LibroEscuelaProfesional', 'Ejemplar', 'Reserva', 'Prestamo', 'Devolucion', 'ValidacionFacial', 'MovimientoInventario']
