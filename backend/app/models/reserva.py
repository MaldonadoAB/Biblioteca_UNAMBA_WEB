from django.db import models


class Reserva(models.Model):
    ESTADOS = [
        ('BORRADOR', 'Borrador'),
        ('PENDIENTE', 'Pendiente'),
        ('ATENDIDA', 'Atendida'),
        ('CANCELADA', 'Cancelada'),
        ('VENCIDA', 'Vencida'),
    ]
    id_reserva = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey(
        "Usuario",
        on_delete=models.DO_NOTHING,
        db_column='id_usuario'
    )
    id_ejemplar = models.ForeignKey(
        "Ejemplar",
        on_delete=models.DO_NOTHING,
        db_column='id_ejemplar'
    )
    fecha_reserva = models.DateTimeField(
        auto_now_add=True
    )
    fecha_limite_recojo = models.DateTimeField()
    estado = models.CharField(
        max_length=9,
        choices=ESTADOS,
        default='BORRADOR'
    )
    observacion = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    class Meta:
        managed = False
        db_table = 'reserva'
        indexes = [
            models.Index(fields=['id_usuario', 'estado'], name='idx_reserva_usuario'),
            models.Index(fields=['id_ejemplar', 'estado'], name='idx_reserva_ejemplar'),
        ]
    def __str__(self):
        return f"Reserva {self.id_reserva}"
