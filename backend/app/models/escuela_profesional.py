from django.db import models


class EscuelaProfesional(models.Model):
    id_escuela = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150, unique=True)
    estado = models.BooleanField(default=True)
    class Meta:
        managed = False
        db_table = 'escuela_profesional'
    def __str__(self):
        return self.nombre
