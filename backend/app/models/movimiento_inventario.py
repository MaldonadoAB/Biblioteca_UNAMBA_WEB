from django.db import models


class MovimientoInventario(models.Model):
    ESTADOS = [
        ('DISPONIBLE', 'Disponible'),
        ('RESERVADO', 'Reservado'),
        ('PRESTADO', 'Prestado'),
        ('NO_DISPONIBLE', 'No disponible'),
    ]
    MOTIVOS = [
        ('RESERVA', 'Reserva'),
        ('CANCELACION', 'Cancelación'),
        ('VENCIMIENTO_RESERVA', 'Vencimiento de reserva'),
        ('PRESTAMO', 'Préstamo'),
        ('DEVOLUCION', 'Devolución'),
        ('MANTENIMIENTO', 'Mantenimiento'),
        ('AJUSTE', 'Ajuste'),
    ]
    id_movimiento = models.AutoField(primary_key=True)
    id_ejemplar = models.ForeignKey(
        "Ejemplar",
        on_delete=models.DO_NOTHING,
        db_column='id_ejemplar'
    )
    id_usuario_operador = models.ForeignKey(
        "Usuario",
        on_delete=models.DO_NOTHING,
        db_column='id_usuario_operador'
    )
    estado_anterior = models.CharField(
        max_length=13,
        choices=ESTADOS
    )
    estado_nuevo = models.CharField(
        max_length=13,
        choices=ESTADOS
    )
    motivo = models.CharField(
        max_length=19,
        choices=MOTIVOS
    )
    observacion = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    fecha_movimiento = models.DateTimeField(
        auto_now_add=True
    )
    class Meta:
        managed = False
        db_table = 'movimiento_inventario'
        indexes = [
            models.Index(fields=['id_ejemplar'], name='idx_movimiento_ejemplar'),
        ]
    def __str__(self):
        return f"Movimiento {self.id_movimiento}"
