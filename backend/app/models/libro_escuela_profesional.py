from django.db import models


class LibroEscuelaProfesional(models.Model):
    pk = models.CompositePrimaryKey(
        'id_libro_id',
        'id_escuela_id'
    )
    id_libro = models.ForeignKey(
        "Libro",
        on_delete=models.DO_NOTHING,
        db_column='id_libro'
    )
    id_escuela = models.ForeignKey(
        "EscuelaProfesional",
        on_delete=models.DO_NOTHING,
        db_column='id_escuela'
    )
    class Meta:
        managed = False
        db_table = 'libro_escuela_profesional'
