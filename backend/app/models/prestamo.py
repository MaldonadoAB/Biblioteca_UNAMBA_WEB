from django.db import models


class Prestamo(models.Model):
    ESTADOS = [
        ('ACTIVO', 'Activo'),
        ('VENCIDO', 'Vencido'),
        ('DEVUELTO', 'Devuelto'),
    ]
    id_prestamo = models.AutoField(primary_key=True)
    id_reserva = models.OneToOneField(
        "Reserva",
        on_delete=models.DO_NOTHING,
        db_column='id_reserva'
    )
    id_bibliotecario = models.ForeignKey(
        "Usuario",
        on_delete=models.DO_NOTHING,
        db_column='id_bibliotecario'
    )
    fecha_prestamo = models.DateTimeField(
        auto_now_add=True
    )
    fecha_vencimiento = models.DateTimeField()
    estado = models.CharField(
        max_length=8,
        choices=ESTADOS,
        default='ACTIVO'
    )
    observacion = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    class Meta:
        managed = False
        db_table = 'prestamo'
        indexes = [
            models.Index(fields=['estado'], name='idx_prestamo_estado'),
        ]
    def __str__(self):
        return f"Préstamo {self.id_prestamo}"
