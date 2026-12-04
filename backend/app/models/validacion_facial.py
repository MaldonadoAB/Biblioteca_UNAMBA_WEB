from django.db import models


class ValidacionFacial(models.Model):
    TIPOS = [
        ('RESERVA', 'Reserva'),
        ('RECOJO', 'Recojo'),
        ('DEVOLUCION', 'Devolución'),
    ]
    RESULTADOS = [
        ('COINCIDE', 'Coincide'),
        ('NO_COINCIDE', 'No coincide'),
        ('ERROR', 'Error'),
    ]
    id_validacion = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey(
        "Usuario",
        on_delete=models.DO_NOTHING,
        db_column='id_usuario',
        related_name='validaciones_usuario'
    )
    id_bibliotecario = models.ForeignKey(
        "Usuario",
        on_delete=models.DO_NOTHING,
        db_column='id_bibliotecario',
        related_name='validaciones_bibliotecario',
        blank=True,
        null=True
    )
    id_reserva = models.ForeignKey(
        "Reserva",
        on_delete=models.DO_NOTHING,
        db_column='id_reserva',
        blank=True,
        null=True
    )
    id_prestamo = models.ForeignKey(
        "Prestamo",
        on_delete=models.DO_NOTHING,
        db_column='id_prestamo',
        blank=True,
        null=True
    )
    tipo = models.CharField(
        max_length=10,
        choices=TIPOS
    )
    resultado = models.CharField(
        max_length=11,
        choices=RESULTADOS
    )
    distancia = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        blank=True,
        null=True
    )
    umbral = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        blank=True,
        null=True
    )
    modelo = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )
    fecha_validacion = models.DateTimeField(
        auto_now_add=True
    )
    class Meta:
        managed = False
        db_table = 'validacion_facial'
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(tipo='RESERVA', id_reserva__isnull=False, id_prestamo__isnull=True)
                    | models.Q(tipo='RECOJO', id_bibliotecario__isnull=False,
                               id_reserva__isnull=False, id_prestamo__isnull=True)
                    | models.Q(tipo='DEVOLUCION', id_bibliotecario__isnull=False,
                               id_reserva__isnull=True, id_prestamo__isnull=False)
                ),
                name='chk_validacion_relacion',
            ),
        ]
        indexes = [
            models.Index(fields=['id_usuario'], name='idx_validacion_usuario'),
            models.Index(fields=['id_reserva'], name='idx_validacion_reserva'),
            models.Index(fields=['id_prestamo'], name='idx_validacion_prestamo'),
        ]
    def __str__(self):
        return f"{self.tipo} - {self.resultado}"
