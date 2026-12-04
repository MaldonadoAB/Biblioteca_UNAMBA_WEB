from django.db import models


class Libro(models.Model):
    id_libro = models.AutoField(primary_key=True)
    titulo = models.CharField(max_length=250)
    autor = models.CharField(max_length=180)
    isbn = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        null=True
    )
    id_categoria = models.ForeignKey(
        "Categoria",
        on_delete=models.DO_NOTHING,
        db_column='id_categoria'
    )
    editorial = models.CharField(
        max_length=150,
        blank=True,
        null=True
    )
    anio_publicacion = models.PositiveSmallIntegerField(
        blank=True,
        null=True
    )
    descripcion = models.TextField(
        blank=True,
        null=True
    )
    imagen_portada = models.BinaryField(
        blank=True,
        null=True
    )
    estado = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )
    class Meta:
        managed = False
        db_table = 'libro'
        indexes = [
            models.Index(fields=['titulo'], name='idx_libro_titulo'),
            models.Index(fields=['autor'], name='idx_libro_autor'),
        ]
    def __str__(self):
        return self.titulo
