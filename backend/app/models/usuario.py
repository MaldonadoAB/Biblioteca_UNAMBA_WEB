from django.db import models
from django.contrib.auth.base_user import AbstractBaseUser


class Usuario(AbstractBaseUser):
    # No agregar columnas de autenticación que no existen en la tabla SQL.
    last_login = None
    USERNAME_FIELD = 'correo'
    EMAIL_FIELD = 'correo'
    is_staff = False
    is_superuser = False
    ROLES = [
        ('ESTUDIANTE', 'Estudiante'),
        ('BIBLIOTECARIO', 'Bibliotecario'),
    ]
    ESTADOS = [
        ('ACTIVO', 'Activo'),
        ('INACTIVO', 'Inactivo'),
    ]
    id_usuario = models.AutoField(primary_key=True)
    codigo_estudiante = models.CharField(
        max_length=6,
        unique=True,
        blank=True,
        null=True
    )
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    correo = models.CharField(
        max_length=150,
        unique=True
    )
    password = models.CharField(max_length=255)
    id_escuela = models.ForeignKey(
        "EscuelaProfesional",
        on_delete=models.DO_NOTHING,
        db_column='id_escuela',
        blank=True,
        null=True
    )
    foto_registro = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    rol = models.CharField(
        max_length=13,
        choices=ROLES,
        default='ESTUDIANTE'
    )
    # Permiso interno exclusivo del personal autorizado.
    es_admin = models.BooleanField(default=False)
    estado = models.CharField(
        max_length=8,
        choices=ESTADOS,
        default='ACTIVO'
    )
    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )
    class Meta:
        managed = False
        db_table = 'usuario'
        constraints = [
            models.CheckConstraint(
                condition=(
                    (models.Q(codigo_estudiante__isnull=True)
                     | models.Q(codigo_estudiante__regex=r'^[0-9]{6}$'))
                    & (~models.Q(rol='ESTUDIANTE')
                       | models.Q(codigo_estudiante__isnull=False))
                ),
                name='chk_usuario_codigo_estudiante',
            ),
            models.CheckConstraint(
                condition=models.Q(es_admin=False) | models.Q(rol='BIBLIOTECARIO'),
                name='chk_usuario_es_admin',
            ),
        ]

    @property
    def puede_registrar_bibliotecarios(self):
        return self.is_active and self.rol == 'BIBLIOTECARIO' and self.es_admin

    @property
    def is_active(self):
        return self.estado == 'ACTIVO'

    @property
    def email(self):
        return self.correo

    def has_perm(self, perm, obj=None):
        return False

    def has_module_perms(self, app_label):
        return False
    def __str__(self):
        return f"{self.nombres} {self.apellidos}"
