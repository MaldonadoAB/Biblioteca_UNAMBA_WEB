from django.db import models


class Ejemplar(models.Model):
    ESTADOS = [
        ('DISPONIBLE', 'Disponible'),
        ('RESERVADO', 'Reservado'),
        ('PRESTADO', 'Prestado'),
        ('NO_DISPONIBLE', 'No disponible'),
    ]
    id_ejemplar = models.AutoField(primary_key=True)
    id_libro = models.ForeignKey(
        "Libro",
        on_delete=models.DO_NOTHING,
        db_column='id_libro'
    )
    codigo_inventario = models.CharField(
        max_length=40,
        unique=True
    )
    estado = models.CharField(
        max_length=13,
        choices=ESTADOS,
        default='DISPONIBLE'
    )
    ubicacion = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )
    class Meta:
        managed = False
        db_table = 'ejemplar'
        indexes = [
            models.Index(fields=['id_libro', 'estado'], name='idx_stock'),
        ]
    def __str__(self):
        return f"{self.codigo_inventario} - {self.id_libro.titulo}"
