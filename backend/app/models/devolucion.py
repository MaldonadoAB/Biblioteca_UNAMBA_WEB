from django.db import models


class Devolucion(models.Model):
    CONDICIONES = [
        ('BUENO', 'Bueno'),
        ('REGULAR', 'Regular'),
        ('DANADO', 'Dañado'),
    ]
    id_devolucion = models.AutoField(primary_key=True)
    id_prestamo = models.OneToOneField(
        "Prestamo",
        on_delete=models.DO_NOTHING,
        db_column='id_prestamo'
    )
    id_bibliotecario = models.ForeignKey(
        "Usuario",
        on_delete=models.DO_NOTHING,
        db_column='id_bibliotecario'
    )
    fecha_devolucion = models.DateTimeField(
        auto_now_add=True
    )
    condicion_libro = models.CharField(
        max_length=7,
        choices=CONDICIONES
    )
    observacion = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    class Meta:
        managed = False
        db_table = 'devolucion'
    def __str__(self):
        return f"Devolución {self.id_devolucion}"
