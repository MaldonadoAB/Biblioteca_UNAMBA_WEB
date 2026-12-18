import csv
import logging

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import BooleanField, Case, Q, Value, When
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from app.forms.categoria_form import CategoriaForm
from app.forms.devolucion_form import DevolucionForm
from app.forms.ejemplar_form import AltaEjemplaresForm, EjemplarForm
from app.forms.libro_form import LibroForm
from app.forms.panel_form import EstadoUsuarioForm
from app.forms.usuario_form import RegistroBibliotecarioForm
from app.forms.prestamo_form import PrestamoForm
from app.forms.reporte_form import ReporteForm
from app.forms.reserva_form import ReservaForm
from app.models import Categoria, Devolucion, Ejemplar, EscuelaProfesional, Libro, MovimientoInventario, Prestamo, Reserva
from app.seguridad import administrador_biblioteca_required, bibliotecario_required
from app.services import inventario as servicio_inventario, libros as servicio_libros, prestamos as servicio_prestamos, reportes as servicio_reportes, reservas as servicio_reservas, usuarios as servicio_usuarios
from app.services.libros import estado_categoria, guardar_categoria
from app.services.prestamos import registrar_devolucion, validar_recojo
from app.services.reportes import generar_reportes as datos_reportes
from app.services.usuarios import estado_estudiante


# Inicio del bibliotecario

@never_cache
@require_GET
@bibliotecario_required
def panel(request):
    return render(request,
        'bibliotecario/inicio.html',
        {'modulo': 'inicio',
            'titulo': 'Vista general',
            **servicio_reportes.resumen_biblioteca()})


# Registro exclusivo de bibliotecarios

@sensitive_post_parameters('password', 'password_confirmacion')
@require_http_methods(['GET', 'POST'])
@administrador_biblioteca_required
def registrar_bibliotecario(request):
    form = RegistroBibliotecarioForm(
        request.POST if request.method == 'POST' else None
    )
    if request.method == 'POST' and form.is_valid():
        try:
            servicio_usuarios.registrar_bibliotecario(
                operador=request.user, **form.cleaned_data,
            )
            messages.success(request, 'Bibliotecario registrado correctamente.')
            return redirect('bib_registrar_bibliotecario')
        except ValidationError as exc:
            form.add_error(None, exc)
        except IntegrityError:
            form.add_error(None, 'No se pudo registrar la cuenta. Comprueba que el correo no esté registrado.')

    return render(request, 'bibliotecario/bibliotecarios.html', {
        'modulo': 'registrar_bibliotecario',
        'titulo': 'Registrar bibliotecarios',
        'form': form,
    })


# Paginacion de los paneles

def paginar(request, queryset):
    filtros = request.GET.copy()
    filtros.pop('pagina', None)
    return {'pagina': Paginator(queryset, 20).get_page(request.GET.get('pagina')),
            'filtros_url': filtros.urlencode()}


# Gestion de libros y portadas

def respuesta_portada(libro):
    if not libro.imagen_portada:
        raise Http404
    foto = bytes(libro.imagen_portada)
    if not foto.startswith((b'\xff\xd8', b'\x89PNG')):
        raise Http404
    respuesta = HttpResponse(foto, content_type='image/png' if foto.startswith(b'\x89PNG') else 'image/jpeg')
    respuesta['X-Content-Type-Options'] = 'nosniff'
    return respuesta


@require_GET
@bibliotecario_required
def libros(request):
    return render(request, 'bibliotecario/libros.html', {
        'modulo': 'libros', 'titulo': 'Libros', **paginar(request, servicio_libros.consultar_libros(request.GET)),
        'categorias': Categoria.objects.order_by('nombre'),
                'escuelas': EscuelaProfesional.objects.filter(estado=True).order_by('nombre')})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def libro_form(request, pk=None):
    objeto = get_object_or_404(Libro, pk=pk) if pk else None
    form = LibroForm(request.POST if request.method == 'POST' else None, request.FILES or None, instance=objeto)
    if request.method == 'POST' and form.is_valid():
        try:
            libro = servicio_libros.guardar_libro(form.cleaned_data, request.user, pk)
            messages.success(request, 'Libro guardado correctamente.')
            return redirect('bib_libro_detalle', pk=libro.pk)
        except (ValidationError, IntegrityError) as exc:
            form.add_error(None,
                exc if isinstance(exc,
                    ValidationError) else 'El ISBN o código de inventario ya existe.')
    return render(request,
        'bibliotecario/libros.html',
        {'modulo': 'libros',
            'titulo': 'Editar libro' if pk else 'Nuevo libro',
            'form': form,
            'volver': 'bib_libros'})


@require_GET
@bibliotecario_required
def libro_detalle(request, pk):
    libro = get_object_or_404(servicio_libros.consultar_libros({}), pk=pk)
    return render(request,
        'bibliotecario/libros.html',
        {'modulo': 'libros',
            'titulo': libro.titulo,
            'libro': libro,
            'ejemplares': libro.ejemplar_set.order_by('codigo_inventario')})


@require_POST
@bibliotecario_required
def libro_estado(request, pk):
    get_object_or_404(Libro, pk=pk)
    servicio_libros.estado_libro(pk, request.POST.get('activo') == '1', request.user)
    messages.success(request, 'Estado del libro actualizado.')
    return redirect('bib_libros')


@require_GET
@bibliotecario_required
def portada(request, pk):
    libro = get_object_or_404(Libro.objects.only('imagen_portada'), pk=pk)
    return respuesta_portada(libro)


# Gestion de categorias

@require_GET
@bibliotecario_required
def categorias(request):
    consulta = Categoria.objects.order_by('nombre')
    if request.GET.get('q'):
        consulta = consulta.filter(nombre__icontains=request.GET['q'])
    if request.GET.get('estado') in ('1', '0'):
        consulta = consulta.filter(estado=request.GET['estado'] == '1')
    return render(request,
        'bibliotecario/categorias.html',
        {'modulo': 'categorias',
            'titulo': 'Categorías',
            **paginar(request,
                consulta)})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def categoria_form(request, pk=None):
    objeto = get_object_or_404(Categoria, pk=pk) if pk else None
    form = CategoriaForm(request.POST if request.method == 'POST' else None, instance=objeto)
    if request.method == 'POST' and form.is_valid():
        try:
            guardar_categoria(form.cleaned_data, request.user, pk)
            messages.success(request, 'Categoría guardada.')
            return redirect('bib_categorias')
        except (ValidationError, IntegrityError) as exc:
            form.add_error(None, exc if isinstance(exc, ValidationError) else 'La categoría ya existe.')
    return render(request,
        'bibliotecario/categorias.html',
        {'modulo': 'categorias',
            'titulo': 'Editar categoría' if pk else 'Nueva categoría',
            'form': form,
            'volver': 'bib_categorias'})


@require_POST
@bibliotecario_required
def categoria_estado(request, pk):
    get_object_or_404(Categoria, pk=pk)
    estado_categoria(pk, request.POST.get('activo') == '1', request.user)
    messages.success(request, 'Estado actualizado.')
    return redirect('bib_categorias')


# Gestion de ejemplares

@require_GET
@bibliotecario_required
def ejemplares(request):
    return render(request,
        'bibliotecario/inventario.html',
        {'modulo': 'ejemplares',
            'titulo': 'Ejemplares',
            'estados': Ejemplar.ESTADOS,
            **paginar(request,
                servicio_inventario.consultar_ejemplares(request.GET))})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def ejemplar_form(request, pk=None):
    objeto = get_object_or_404(Ejemplar, pk=pk) if pk else None
    form = (EjemplarForm(request.POST if request.method == 'POST' else None, instance=objeto)
            if pk else AltaEjemplaresForm(request.POST if request.method == 'POST' else None))
    if request.method == 'POST' and form.is_valid():
        try:
            if pk:
                servicio_inventario.editar_ejemplar(pk,
                    form.cleaned_data['ubicacion'],
                    form.cleaned_data['estado'],
                    request.user)
            else:
                servicio_inventario.agregar_ejemplares(form.cleaned_data['libro'].pk,
                    form.cleaned_data['cantidad'],
                    form.cleaned_data['ubicacion'],
                    request.user)
            messages.success(request, 'Ejemplares actualizados.')
            return redirect('bib_ejemplares')
        except (ValidationError, IntegrityError) as exc:
            form.add_error(None,
                exc if isinstance(exc,
                    ValidationError) else 'No se pudo generar un código único. Inténtalo de nuevo.')
    return render(request,
        'bibliotecario/inventario.html',
        {'modulo': 'ejemplares',
            'titulo': 'Editar ejemplar' if pk else 'Agregar ejemplares',
            'form': form,
            'volver': 'bib_ejemplares'})


# Inventario y movimientos

@require_GET
@bibliotecario_required
def inventario(request):
    movimientos = MovimientoInventario.objects.select_related('id_ejemplar__id_libro',
        'id_usuario_operador').defer(
        'id_ejemplar__id_libro__imagen_portada',
            'id_usuario_operador__password',
            'id_usuario_operador__foto_registro')
    if request.GET.get('q'):
        movimientos = movimientos.filter(Q(id_ejemplar__codigo_inventario__icontains=request.GET['q']) | Q(id_ejemplar__id_libro__titulo__icontains=request.GET['q']))
    return render(request,
        'bibliotecario/inventario.html',
        {'modulo': 'inventario',
            'titulo': 'Inventario',
            'estados': Ejemplar.ESTADOS,
        'movimientos': movimientos.order_by('-fecha_movimiento',
                    '-pk')[:100],
                **paginar(request,
                    servicio_inventario.consultar_ejemplares(request.GET))})


# Gestion de reservas

logger = logging.getLogger(__name__)


@require_GET
@bibliotecario_required
def reservas(request):
    return render(request,
        'bibliotecario/reservas.html',
        {'modulo': 'reservas',
            'titulo': 'Reservas',
            'estados': Reserva.ESTADOS,
            'buscar_placeholder': 'Código, estudiante o libro',
            **paginar(request,
                servicio_reservas.consultar_reservas(request.GET))})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def nueva_reserva(request):
    if request.method == 'POST':
        servicio_reservas.sincronizar_reservas_vencidas(request.user)
        servicio_prestamos.sincronizar_prestamos_vencidos(request.user)
    form = ReservaForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            servicio_reservas.registrar_reserva(**form.cleaned_data, operador=request.user)
            messages.success(request, 'Reserva registrada. El ejemplar quedó apartado.')
            return redirect('bib_reservas')
        except ValidationError as exc:
            form.add_error(None, exc)
    return render(request,
        'bibliotecario/reservas.html',
        {'modulo': 'reservas',
            'titulo': 'Nueva reserva',
            'form': form,
            'volver': 'bib_reservas'})


@require_POST
@bibliotecario_required
def cancelar_reserva(request, pk):
    get_object_or_404(Reserva, pk=pk)
    try:
        servicio_reservas.cerrar_reserva(pk, request.user, vencida=request.POST.get('accion') == 'vencer')
        messages.success(request, 'Reserva cerrada y disponibilidad actualizada.')
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
    return redirect('bib_reservas')


# Gestion de prestamos y recojo

@require_GET
@bibliotecario_required
def prestamos(request):
    return render(request,
        'bibliotecario/prestamos.html',
        {'modulo': 'prestamos',
            'titulo': 'Préstamos',
            'estados': Prestamo.ESTADOS,
            'buscar_placeholder': 'Código, estudiante o libro',
            **paginar(request,
                servicio_prestamos.consultar_prestamos(request.GET))})


@require_GET
@bibliotecario_required
def recojo(request, pk):
    reservas = servicio_reservas.consultar_reservas({}).annotate(
        tiene_portada=Case(
            When(id_ejemplar__id_libro__imagen_portada__isnull=False, then=Value(True)),
            default=Value(False), output_field=BooleanField(),
        ),
    )
    reserva = get_object_or_404(reservas, pk=pk)
    valida = reserva.estado == 'PENDIENTE' and reserva.fecha_limite_recojo > timezone.now()
    return render(request,
        'bibliotecario/prestamos.html',
        {'modulo': 'prestamos',
            'titulo': 'Confirmar recojo del libro',
            'reserva': reserva,
            'valida': valida,
            'form': PrestamoForm()})


@sensitive_post_parameters('foto', 'captura_token')
@require_POST
@bibliotecario_required
def verificar_recojo(request, pk):
    if int(request.META.get('CONTENT_LENGTH') or 0) > 900_000:
        return JsonResponse({'mensaje': 'La captura es demasiado grande.'}, status=413)
    form = PrestamoForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'mensaje': ' '.join(str(error) for errores in form.errors.values() for error in errores)},
            status=400)
    try:
        certificado = validar_recojo(pk, request.user, **form.cleaned_data, foto=request.POST.get('foto', ''),
            captura_token=request.POST.get('captura_token',
                    ''),
                consentimiento=True, sesion_operador=request.session.session_key)
        if certificado is None:
            return JsonResponse({'mensaje': 'El rostro no coincide. Repite la verificación.'}, status=400)
        return JsonResponse({
            'mensaje': 'Identidad verificada. Ya puedes confirmar la entrega.',
            'verificado': True, 'certificado': certificado,
            'vigencia': servicio_prestamos.SEGUNDOS_VERIFICACION_RECOJO,
        })
    except ValidationError as exc:
        return JsonResponse({'mensaje': ' '.join(exc.messages)},
            status=429 if getattr(exc,
                'code',
                None) == 'en_curso' else 400)
    except Reserva.DoesNotExist as exc:
        raise Http404 from exc
    except Exception:
        logger.exception('No se pudo verificar la identidad para el recojo.')
        return JsonResponse({'mensaje': 'No se pudo verificar la identidad. Repite la verificación facial.'},
            status=503)


@sensitive_post_parameters('certificado')
@require_POST
@bibliotecario_required
def confirmar_recojo(request, pk):
    form = PrestamoForm(request.POST)
    if not form.is_valid():
        return JsonResponse({
            'mensaje': ' '.join(str(error) for errores in form.errors.values() for error in errores),
        }, status=400)
    try:
        prestamo = servicio_prestamos.confirmar_recojo_verificado(
            pk, request.user, **form.cleaned_data,
            certificado=request.POST.get('certificado', ''),
            sesion_operador=request.session.session_key,
        )
        return JsonResponse({
            'mensaje': 'Entrega confirmada. Préstamo registrado.', 'prestamo': prestamo.pk,
        })
    except ValidationError as exc:
        return JsonResponse({'mensaje': ' '.join(exc.messages)}, status=400)
    except Reserva.DoesNotExist as exc:
        raise Http404 from exc
    except Exception:
        logger.exception('No se pudo confirmar la entrega del libro.')
        return JsonResponse({
            'mensaje': 'No se confirmó la entrega. Consulta los préstamos antes de repetir.',
        }, status=503)


# Gestion de devoluciones

@require_GET
@bibliotecario_required
def devoluciones(request):
    consulta = Devolucion.objects.select_related('id_prestamo__id_reserva__id_usuario',
        'id_prestamo__id_reserva__id_ejemplar__id_libro').defer(
        'id_prestamo__id_reserva__id_usuario__password',
            'id_prestamo__id_reserva__id_usuario__foto_registro',
            'id_prestamo__id_reserva__id_ejemplar__id_libro__imagen_portada')
    busqueda = request.GET.get('q', '')
    if busqueda:
        consulta = consulta.filter(Q(id_prestamo__id_reserva__id_usuario__codigo_estudiante__icontains=busqueda) | Q(id_prestamo__id_reserva__id_ejemplar__id_libro__titulo__icontains=busqueda))
    return render(request,
        'bibliotecario/devoluciones.html',
        {'modulo': 'devoluciones',
            'titulo': 'Devoluciones',
            **paginar(request,
                consulta.order_by('-fecha_devolucion',
                    '-pk'))})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def devolver(request, pk):
    prestamo = get_object_or_404(Prestamo.objects.select_related('id_reserva__id_ejemplar__id_libro').defer('id_reserva__id_ejemplar__id_libro__imagen_portada'),
        pk=pk)
    form = DevolucionForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            registrar_devolucion(pk, operador=request.user, **form.cleaned_data)
            messages.success(request, 'Devolución registrada. El inventario se actualizó.')
            return redirect('bib_devoluciones')
        except ValidationError as exc:
            form.add_error(None, exc)
    return render(request,
        'bibliotecario/devoluciones.html',
        {'modulo': 'devoluciones',
            'titulo': f'Devolver: {prestamo.id_reserva.id_ejemplar.id_libro.titulo}',
            'form': form,
            'volver': 'bib_prestamos'})


# Gestion de estudiantes

@require_GET
@bibliotecario_required
def usuarios(request):
    return render(request, 'bibliotecario/usuarios.html', {'modulo': 'usuarios', 'titulo': 'Estudiantes',
        'escuelas': EscuelaProfesional.objects.order_by('nombre'),
                **paginar(request,
                    servicio_usuarios.consultar_estudiantes(request.GET))})


@require_GET
@bibliotecario_required
def detalle_usuario(request, pk):
    alumno = get_object_or_404(servicio_usuarios.consultar_estudiantes({}), pk=pk)
    return render(request,
        'bibliotecario/usuarios.html',
        {'modulo': 'usuarios',
            'titulo': 'Historial del estudiante',
            'alumno': alumno,
        'reservas': servicio_reservas.consultar_reservas({}).filter(id_usuario=alumno)[:100],
        'prestamos': servicio_prestamos.consultar_prestamos({}).filter(id_reserva__id_usuario=alumno)[:100]})


@require_POST
@bibliotecario_required
def usuario_estado(request, pk):
    get_object_or_404(servicio_usuarios.consultar_estudiantes({}), pk=pk)
    form = EstadoUsuarioForm(request.POST)
    if form.is_valid():
        estado_estudiante(pk, form.cleaned_data['estado'], request.user)
        messages.success(request, 'Estado de la cuenta actualizado.')
    else:
        messages.error(request, 'Selecciona un estado válido.')
    return redirect('bib_usuario_detalle', pk=pk)


# Gestion de recomendaciones

@require_GET
@bibliotecario_required
def recomendaciones_panel(request):
    """Panel para administrar los libros recomendados."""

    filtros = {
        'q': request.GET.get('q', ''),
        'estado': request.GET.get('estado', ''),
    }

    consulta = servicio_libros.recomendaciones_administracion(
        filtros,
        request.user
    )

    busqueda_libros = request.GET.get('buscar_libro', '').strip()

    libros_disponibles = servicio_libros.libros_para_recomendar(
        {'q': busqueda_libros},
        request.user
    )[:12]

    return render(
        request,
        'bibliotecario/libros.html',
        {
            'modulo': 'recomendaciones',
            'titulo': 'Libros recomendados',
            **paginar(request, consulta),
            'libros_disponibles': libros_disponibles,
            'buscar_libro': busqueda_libros,
        }
    )


@require_POST
@bibliotecario_required
def agregar_recomendacion(request):
    """Agregar un libro a las recomendaciones."""

    try:
        libro_id = int(request.POST.get('libro_id', ''))

        servicio_libros.agregar_recomendacion(
            libro_id,
            request.user
        )

        messages.success(
            request,
            'Libro agregado a las recomendaciones correctamente.'
        )

    except (ValueError, TypeError):
        messages.error(request, 'Selecciona un libro válido.')

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')


@require_POST
@bibliotecario_required
def cambiar_estado_recomendacion(request, pk):
    """Activar o desactivar una recomendación."""

    valor = request.POST.get('activo')

    if valor not in ('0', '1'):
        messages.error(request, 'El estado seleccionado no es válido.')
        return redirect('bib_recomendaciones')

    try:
        servicio_libros.cambiar_estado_recomendacion(
            pk,
            valor == '1',
            request.user
        )

        messages.success(
            request,
            'Estado de la recomendación actualizado.'
        )

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')


@require_POST
@bibliotecario_required
def retirar_recomendacion(request, pk):
    """Retirar una recomendación sin eliminar el libro."""

    try:
        servicio_libros.retirar_recomendacion(
            pk,
            request.user
        )

        messages.success(
            request,
            'Recomendación retirada correctamente.'
        )

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')


@require_POST
@bibliotecario_required
def mover_recomendacion(request, pk):
    """Cambiar la posición de una recomendación."""

    try:
        direccion = int(request.POST.get('direccion', ''))

        servicio_libros.mover_recomendacion(
            pk,
            direccion,
            request.user
        )

        messages.success(
            request,
            'Orden de recomendaciones actualizado.'
        )

    except (ValueError, TypeError):
        messages.error(request, 'La dirección indicada no es válida.')

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')


# Reportes y exportacion CSV

@require_GET
@bibliotecario_required
def reportes(request):
    form = ReporteForm(request.GET)
    datos = datos_reportes(**form.cleaned_data) if form.is_valid() else None
    if datos is not None and request.GET.get('exportar') == 'csv':
        respuesta = HttpResponse(content_type='text/csv; charset=utf-8')
        respuesta['Content-Disposition'] = 'attachment; filename="reporte-biblioteca.csv"'
        respuesta.write('\ufeff')
        escritor_csv = csv.writer(respuesta)
        escritor_csv.writerow(['Sección', 'Indicador', 'Cantidad'])
        for clave, titulo in [('total_reservas',
                'Reservas'),
            ('total_prestamos',
                'Préstamos'),
            ('total_devoluciones',
                'Devoluciones'),
            ('total_vencidos',
                'Vencidos')]:
            escritor_csv.writerow(['Resumen', titulo, datos[clave]])
        for fila in datos['solicitados']:
            titulo = fila['id_ejemplar__id_libro__titulo']
            escritor_csv.writerow(['Libros solicitados',
                    "'"+titulo if titulo.startswith(('=',
                            '+',
                            '-',
                            '@')) else titulo,
                    fila['total']])
        for fila in datos['disponibilidad']:
            escritor_csv.writerow(['Disponibilidad actual', fila['estado'], fila['total']])
        for fila in datos['periodos']:
            escritor_csv.writerow(['Préstamos mensuales', fila['mes'].strftime('%Y-%m'), fila['total']])
        for fila in datos['reservas_estado']:
            escritor_csv.writerow(['Reservas por estado', fila['estado_actual'], fila['total']])
        for fila in datos['condiciones']:
            escritor_csv.writerow(['Devoluciones por condición', fila['condicion_libro'], fila['total']])
        return respuesta
    return render(request,
        'bibliotecario/reportes.html',
        {'modulo': 'reportes',
            'titulo': 'Reportes',
            'form': form,
            'reporte': datos})
