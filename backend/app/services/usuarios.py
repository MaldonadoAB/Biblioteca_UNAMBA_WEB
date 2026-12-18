import math
import re
import secrets

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import BooleanField, Case, CharField, DateTimeField, F, Q, Value, When
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.utils.translation import override
from django.urls import reverse

from app.models import EscuelaProfesional, Usuario
from app.reconocimiento_facial.almacenamiento_fotos import eliminar_rostro, guardar_rostro, reemplazar_rostro
from app.reconocimiento_facial.validacion_captura import validar_captura
from app.seguridad import exigir_bibliotecario, id_filtro_valido


# Registro de estudiantes

def validar_datos_estudiante(*, codigo_estudiante, nombres, apellidos, correo,
                            escuela, password, password_confirmacion):
    """Validar también aquí para impedir saltarse las reglas fuera de la vista."""
    codigo = str(codigo_estudiante).strip()
    nombres, apellidos = nombres.strip(), apellidos.strip()
    correo = correo.strip().lower()
    errores = []
    if not re.fullmatch(r'[0-9]{6}', codigo):
        errores.append('El código de estudiante debe tener exactamente seis dígitos.')
    if not nombres or not apellidos or len(nombres) > 100 or len(apellidos) > 100:
        errores.append('Nombres y apellidos son obligatorios y admiten hasta 100 caracteres.')
    try:
        validate_email(correo)
    except ValidationError:
        errores.append('Ingresa un correo válido.')
    if correo != f'{codigo}@unamba.edu.pe' or len(correo) > 150:
        errores.append('El correo institucional debe ser tu código seguido de @unamba.edu.pe.')
    if not password or password != password_confirmacion:
        errores.append('Las contraseñas son obligatorias y deben coincidir.')
    if len(password) > 1024:
        errores.append('La contraseña es demasiado larga.')
    if errores:
        raise ValidationError(errores)

    usuario = Usuario(
        codigo_estudiante=codigo, nombres=nombres, apellidos=apellidos,
        correo=correo, rol='ESTUDIANTE', estado='ACTIVO',
    )
    # Los validadores existentes se aplican a las columnas reales del usuario.
    with override('es'):
        validate_password(password, user=usuario)
    escuela_id = getattr(escuela, 'pk', escuela)
    try:
        usuario.id_escuela = EscuelaProfesional.objects.get(pk=escuela_id, estado=True)
    except (EscuelaProfesional.DoesNotExist, ValueError, TypeError):
        errores.append('Selecciona una escuela profesional existente y activa.')
    if Usuario.objects.filter(codigo_estudiante=codigo).exists():
        errores.append('El código de estudiante ya está registrado.')
    if Usuario.objects.filter(correo__iexact=correo).exists():
        errores.append('El correo institucional ya está registrado.')
    if errores:
        raise ValidationError(errores)
    return usuario


def registrar_estudiante(*, foto_registro=None, captura_token=None,
                        consentimiento_facial=False, **datos):

    foto = validar_captura(
        foto_registro,
        captura_token,
        consentimiento_facial
    )

    ruta = None

    try:
        with transaction.atomic():
            usuario = validar_datos_estudiante(**datos)

            usuario.id_escuela = (
                EscuelaProfesional.objects
                .select_for_update().get(
                    pk=usuario.id_escuela_id,
                    estado=True
                )
            )

            usuario.password = make_password(datos['password'])

            ruta = guardar_rostro(usuario, foto)
            usuario.foto_registro = ruta

            usuario.save(force_insert=True)

    except Exception as exc:
        if ruta:
            eliminar_rostro(ruta)

        if isinstance(exc, EscuelaProfesional.DoesNotExist):
            raise ValidationError(
                'La escuela seleccionada ya no está activa.'
            ) from exc

        if isinstance(exc, IntegrityError):
            if exc.args and exc.args[0] == 1062:
                raise ValidationError(
                    'El código o correo ya está registrado.'
                ) from exc

        raise

    return usuario


# Registro privado de bibliotecarios

@transaction.atomic
def registrar_bibliotecario(*, operador, nombres, apellidos, correo,
                            password, password_confirmacion):
    exigir_bibliotecario(operador)
    # Comprobar el permiso vigente en la base de datos, no solo en el menú.
    autorizado = Usuario.objects.select_for_update().filter(
        pk=operador.pk, rol='BIBLIOTECARIO', estado='ACTIVO', es_admin=True,
    ).exists()
    if not autorizado:
        raise PermissionDenied('No tienes permiso para registrar bibliotecarios.')

    nombres, apellidos = nombres.strip(), apellidos.strip()
    correo = correo.strip().lower()
    if not nombres or not apellidos or len(nombres) > 100 or len(apellidos) > 100:
        raise ValidationError('Completa los nombres y apellidos (máximo 100 caracteres).')
    validate_email(correo)
    if len(correo) > 150:
        raise ValidationError('El correo es demasiado largo.')
    if not password or password != password_confirmacion or len(password) > 1024:
        raise ValidationError('Las contraseñas deben coincidir y ser válidas.')
    if Usuario.objects.filter(correo__iexact=correo).exists():
        raise ValidationError('Este correo ya está registrado.')

    # No se aceptan roles ni permisos enviados por el formulario.
    usuario = Usuario(
        nombres=nombres, apellidos=apellidos, correo=correo,
        rol='BIBLIOTECARIO', es_admin=False, estado='ACTIVO',
    )
    with override('es'):
        validate_password(password, user=usuario)
    usuario.set_password(password)
    usuario.save(force_insert=True)
    return usuario


# Sesiones locales de desarrollo

SALT = 'biblioteca.desarrollo.local'


def obtener_operador_desarrollo():
    """Operador técnico exclusivo de las entradas explícitas de desarrollo."""
    if not settings.DEBUG:
        raise PermissionDenied
    operador, creado = Usuario.objects.get_or_create(
        correo='operador.desarrollo@biblioteca.local', defaults={
            'nombres': 'Operador', 'apellidos': 'Desarrollo local',
            'rol': 'BIBLIOTECARIO', 'estado': 'ACTIVO', 'password': make_password(None),
        })
    if operador.rol != 'BIBLIOTECARIO' or not operador.is_active:
        raise PermissionDenied('El operador de desarrollo debe ser bibliotecario y estar activo.')
    return operador, creado


def emitir_acceso(operador):
    if not settings.DEBUG or operador.rol != 'BIBLIOTECARIO' or not operador.is_active:
        raise PermissionDenied
    nonce = secrets.token_urlsafe(32)
    sesion = SessionStore()
    sesion['operador_desarrollo'] = operador.pk
    sesion['nonce'] = nonce
    sesion.set_expiry(300)
    sesion.create()
    return signing.dumps({'sesion': sesion.session_key, 'nonce': nonce}, salt=SALT)


def generar_enlace_desarrollo(*, operador_id=None, crear_operador=False, puerto=8000):
    """Generar el enlace local antes disponible mediante el comando de gestión."""
    if not settings.DEBUG:
        raise PermissionDenied('Este acceso solo funciona con DEBUG=True.')
    if not isinstance(puerto, int) or not 1 <= puerto <= 65535:
        raise ValidationError('Puerto inválido.')
    if crear_operador and operador_id is not None:
        raise ValidationError('Elige un operador existente o crear el operador técnico.')
    if crear_operador:
        operador, _ = obtener_operador_desarrollo()
    elif operador_id is not None:
        try:
            operador = Usuario.objects.get(pk=operador_id)
        except Usuario.DoesNotExist as exc:
            raise ValidationError('No existe ese operador.') from exc
    else:
        raise ValidationError('Indica un operador o solicita crear el operador técnico.')
    token = emitir_acceso(operador)
    ruta = reverse('bib_acceso_desarrollo', kwargs={'token': token})
    return f'http://localhost:{puerto}{ruta}'


def comprobar_acceso(token, consumir=False):
    try:
        datos = signing.loads(token, salt=SALT, max_age=300)
        with transaction.atomic():
            consulta = Session.objects.select_for_update() if consumir else Session.objects
            sesion = consulta.get(session_key=datos['sesion'], expire_date__gt=timezone.now())
            contenido = sesion.get_decoded()
            if not constant_time_compare(contenido.get('nonce', ''), datos['nonce']):
                raise ValidationError('Acceso inválido.')
            operador = Usuario.objects.get(pk=contenido['operador_desarrollo'],
                rol='BIBLIOTECARIO',
                estado='ACTIVO')
            if consumir:
                sesion.delete()
            return operador
    except (signing.BadSignature,
        Session.DoesNotExist,
        Usuario.DoesNotExist,
        KeyError,
        TypeError,
        ValidationError) as exc:
        raise ValidationError('El acceso venció o ya se utilizó. Genera otro desde la terminal.') from exc


# Consultas y perfil del estudiante

def exigir_estudiante(usuario):
    if not isinstance(usuario, Usuario) or not usuario.pk or not usuario.is_active or usuario.rol != 'ESTUDIANTE':
        raise PermissionDenied('Se requiere una cuenta de estudiante activa.')


def mis_reservas(usuario, filtros=None):
    from app.services import reservas as servicio_reservas

    exigir_estudiante(usuario)
    return servicio_reservas.consultar_reservas(filtros or {}).filter(id_usuario=usuario).annotate(
        tiene_portada=Case(When(id_ejemplar__id_libro__imagen_portada__isnull=False, then=Value(True)),
            default=Value(False), output_field=BooleanField()))


def mis_prestamos(usuario, filtros=None):
    from app.services import prestamos as servicio_prestamos

    exigir_estudiante(usuario)
    return servicio_prestamos.consultar_prestamos(filtros or {}).filter(id_reserva__id_usuario=usuario).annotate(
        tiene_portada=Case(When(id_reserva__id_ejemplar__id_libro__imagen_portada__isnull=False, then=Value(True)),
            default=Value(False), output_field=BooleanField()))


def indicar_plazos(prestamos):
    ahora = timezone.now()
    for prestamo in prestamos:
        prestamo.dias_restantes = math.ceil(
            (prestamo.fecha_vencimiento - ahora).total_seconds() / 86400
        )
    return prestamos


def avisos_estudiante(usuario):
    reservas = mis_reservas(usuario).filter(estado_actual='PENDIENTE').order_by('fecha_limite_recojo')[:3]
    prestamos = mis_prestamos(usuario).exclude(estado='DEVUELTO').order_by('fecha_vencimiento')[:6]
    avisos = []

    for reserva in reservas:
        avisos.append({
            'tipo': 'recojo',
            'texto': 'Tienes un libro pendiente de recojo.',
            'libro': reserva.id_ejemplar.id_libro.titulo,
            'fecha': reserva.fecha_limite_recojo,
            'reserva': reserva.pk
        })

    for prestamo in indicar_plazos(prestamos):
        if prestamo.estado_actual == 'VENCIDO' or prestamo.dias_restantes <= 3:
            avisos.append({
                'tipo': 'vencido' if prestamo.estado_actual == 'VENCIDO' else 'proximo',
                'texto': 'Devolución vencida.' if prestamo.estado_actual == 'VENCIDO' else 'Tu devolución se acerca.',
                'libro': prestamo.id_reserva.id_ejemplar.id_libro.titulo,
                'fecha': prestamo.fecha_vencimiento
            })

    return avisos


def resumen_estudiante(usuario):
    from app.services.libros import catalogo_estudiante

    reservas = mis_reservas(usuario)
    prestamos = mis_prestamos(usuario)
    libros = catalogo_estudiante({})

    return {
        'pendientes': reservas.filter(estado_actual='PENDIENTE').count(),
        'activos': prestamos.exclude(estado='DEVUELTO').count(),
        'vencidos': prestamos.filter(estado_actual='VENCIDO').count(),
        'disponibles': libros.filter(disponibles__gt=0)[:4],
        'recientes': libros.order_by('-fecha_registro', '-pk')[:4],
        'recomendados': libros.filter(
            libroescuelaprofesional__id_escuela_id=usuario.id_escuela_id
        ).distinct()[:4] if usuario.id_escuela_id else libros.none(),
    }


def historial_estudiante(usuario, desde=None, hasta=None, tipo='', estado=''):
    from app.services import reportes as servicio_reportes

    # Las relaciones uno a uno conservan una fila por reserva, incluso si
    # el mismo libro o ejemplar se solicitó en diferentes ocasiones.
    ahora = timezone.now()
    consulta = mis_reservas(usuario).annotate(
        libro_pk=F('id_ejemplar__id_libro_id'),
        libro_titulo=F('id_ejemplar__id_libro__titulo'),
        prestamo_pk=F('prestamo__pk'),
        devolucion_pk=F('prestamo__devolucion__pk'),
        fecha_prestamo=F('prestamo__fecha_prestamo'),
        fecha_vencimiento=F('prestamo__fecha_vencimiento'),
        fecha_devolucion=F('prestamo__devolucion__fecha_devolucion'),
        condicion_devolucion=F('prestamo__devolucion__condicion_libro'),
        observacion_prestamo=F('prestamo__observacion'),
        observacion_devolucion=F('prestamo__devolucion__observacion'),
        estado_historial=Case(
            When(
                Q(prestamo__devolucion__isnull=False) | Q(prestamo__estado='DEVUELTO'),
                then=Value('DEVUELTO'),
            ),
            When(prestamo__isnull=False, then=Case(
                When(
                    Q(prestamo__estado='VENCIDO') | Q(prestamo__fecha_vencimiento__lte=ahora),
                    then=Value('VENCIDO'),
                ),
                default=Value('PRESTADO'),
                output_field=CharField(),
            )),
            When(estado='CANCELADA', then=Value('CANCELADO')),
            When(estado_actual='VENCIDA', then=Value('VENCIDO')),
            default=Value('RESERVADO'),
            output_field=CharField(),
        ),
    ).annotate(
        fecha_actividad=Case(
            When(estado_historial='VENCIDO', then=Coalesce(
                'fecha_vencimiento', 'fecha_limite_recojo',
            )),
            default=Coalesce('fecha_devolucion', 'fecha_prestamo', 'fecha_reserva'),
            output_field=DateTimeField(),
        ),
    )

    campos_fecha = {
        'reserva': 'fecha_reserva',
        'prestamo': 'fecha_prestamo',
        'devolucion': 'fecha_devolucion',
    }
    if tipo == 'prestamo':
        consulta = consulta.filter(prestamo_pk__isnull=False)
    elif tipo == 'devolucion':
        consulta = consulta.filter(devolucion_pk__isnull=False)

    # El periodo encuentra los ciclos con actividad en esas fechas, pero
    # mantiene el estado actual y el detalle completo de cada operación.
    if desde or hasta:
        campos = [campos_fecha[tipo]] if tipo in campos_fecha else campos_fecha.values()
        consultas = [
            servicio_reportes.filtrar_periodo(consulta, campo, desde, hasta)
            for campo in campos
        ]
        consulta = consultas[0]
        for periodo in consultas[1:]:
            consulta = consulta | periodo
    if estado:
        consulta = consulta.filter(estado_historial=estado)
    return consulta.order_by('-fecha_actividad', '-pk')


@transaction.atomic
def cambiar_password(usuario, datos):
    from app.forms.usuario_form import CambioPasswordForm

    exigir_estudiante(usuario)

    try:
        actual = Usuario.objects.select_for_update().get(
            pk=usuario.pk,
            rol='ESTUDIANTE',
            estado='ACTIVO'
        )

    except Usuario.DoesNotExist as exc:
        raise ValidationError(
            'Tu cuenta ya no está activa. Vuelve a iniciar sesión.'
        ) from exc

    form = CambioPasswordForm(actual, datos)

    if not form.is_valid():
        raise ValidationError([
            str(error)
            for errores in form.errors.values()
            for error in errores
        ])

    actual = form.save(commit=False)
    actual.save(update_fields=['password'])

    return actual


@transaction.atomic
def estado_estudiante(pk, estado, operador):
    exigir_bibliotecario(operador)

    if estado not in dict(Usuario.ESTADOS):
        raise ValidationError('Estado de cuenta inválido.')

    usuario = Usuario.objects.select_for_update().get(
        pk=pk,
        rol='ESTUDIANTE'
    )

    usuario.estado = estado
    usuario.save(update_fields=['estado'])

    return usuario


@transaction.atomic
def actualizar_fotografia(usuario, datos):
    exigir_estudiante(usuario)

    llave = f'actualizar-foto:{usuario.pk}'

    if not cache.add(llave, True, timeout=15):
        raise ValidationError(
            'Espera unos segundos antes de volver a intentarlo.'
        )

    try:
        actual = Usuario.objects.select_for_update().get(
            pk=usuario.pk,
            rol='ESTUDIANTE',
            estado='ACTIVO'
        )

    except Usuario.DoesNotExist as exc:
        raise ValidationError(
            'Tu cuenta ya no está activa.'
        ) from exc

    if not actual.check_password(datos['password']):
        raise ValidationError(
            'La contraseña actual es incorrecta.'
        )

    fotografia = validar_captura(
        datos['foto_registro'],
        datos['captura_token'],
        True,  # Cuenta activa y contraseña comprobadas; aceptación en el registro.
        exigir_vitalidad=True
    )

    if actual.foto_registro:
        reemplazar_rostro(
            actual.foto_registro,
            fotografia
        )

    else:
        actual.foto_registro = guardar_rostro(
            actual,
            fotografia
        )

        actual.save(update_fields=['foto_registro'])

    return actual


# Consultas de consultar_estudiantes

def consultar_estudiantes(filtros):
    consulta = Usuario.objects.filter(rol='ESTUDIANTE').defer('password',
        'foto_registro').select_related('id_escuela')
    if filtros.get('q'):
        busqueda = filtros['q']
        consulta = consulta.filter(Q(codigo_estudiante__icontains=busqueda) | Q(nombres__icontains=busqueda)
                       | Q(apellidos__icontains=busqueda) | Q(correo__icontains=busqueda))
    if id_filtro_valido(filtros.get('escuela')):
        consulta = consulta.filter(id_escuela_id=filtros['escuela'])
    if filtros.get('estado') in dict(Usuario.ESTADOS):
        consulta = consulta.filter(estado=filtros['estado'])
    return consulta.order_by('apellidos', 'nombres')
