from django.db import models


class LibroRecomendado(models.Model):
    """Libro seleccionado por el bibliotecario para aparecer en el inicio."""

    id_recomendacion = models.AutoField(primary_key=True)
    id_libro = models.OneToOneField(
        "Libro",
        on_delete=models.DO_NOTHING,
        db_column="id_libro",
        related_name="recomendacion_inicio",
    )
    posicion = models.PositiveSmallIntegerField(default=1)
    activo = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "libro_recomendado"
        ordering = ["posicion", "id_recomendacion"]

    def __str__(self):
        return f"{self.id_libro.titulo} (posición {self.posicion})"
