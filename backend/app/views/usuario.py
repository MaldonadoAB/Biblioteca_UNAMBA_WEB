import logging

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import Resolver404, resolve, reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST, require_http_methods

from app.forms import LoginForm, RegistroForm
from app.models import Usuario
from app.seguridad import es_local
from app.services.usuarios import comprobar_acceso, obtener_operador_desarrollo, registrar_estudiante


# Inicio y cierre de sesion y registro

ERROR_LOGIN = 'Correo o contraseña incorrectos.'


logger = logging.getLogger(__name__)


def destino_reserva(request):
    destino = (
        request.POST.get('next', '')
        if request.method == 'POST'
        else request.GET.get('next', '')
    )

    if (
        not destino.startswith('/')
        or destino.startswith('//')
        or '\\' in destino
    ):
        return ''

    try:
        ruta = resolve(destino)

    except (Resolver404, ValueError):
        return ''

    if ruta.url_name == 'est_reservar' and 'pk' in ruta.kwargs:
        return reverse(
            'est_reservar',
            kwargs={'pk': ruta.kwargs['pk']}
        )

    return ''


def redirigir_acceso(usuario, destino):
    if destino and usuario.rol == 'ESTUDIANTE':
        return redirect(destino)

    return redirect('mi_cuenta')


@sensitive_post_parameters('password')
@never_cache
@require_http_methods(['GET', 'POST'])
def login_view(request):

    destino = destino_reserva(request)

    if isinstance(request.user, Usuario) and request.user.is_active:
        return redirigir_acceso(request.user, destino)

    form = LoginForm(
        request.POST if request.method == 'POST' else None
    )

    estado_http = 200

    if request.method == 'POST':

        if form.is_valid():

            try:

                usuario = authenticate(
                    request,
                    correo=form.cleaned_data['email'],
                    password=form.cleaned_data['password'],
                )

                if usuario is not None:

                    login(request, usuario)

                    request.session.set_expiry(
                        60 * 60 * 24 * 14
                        if form.cleaned_data['remember']
                        else 0
                    )

                    return redirigir_acceso(usuario, destino)

                form.add_error(None, ERROR_LOGIN)

            except DatabaseError:

                logger.exception(
                    'No se pudo acceder al servicio de inicio de sesión.'
                )

                form.add_error(
                    None,
                    'El servicio de acceso no está disponible. '
                    'Inténtalo más tarde.'
                )

                estado_http = 503

        else:
            form.add_error(None, 'Revisa los campos marcados.')

    return render(request, 'usuario/acceso.html', {
        'form': form,
        'next': destino,
    }, status=estado_http)


@sensitive_post_parameters(
    'password',
    'password_confirmacion',
    'foto_registro',
    'captura_token'
)
@never_cache
@require_http_methods(['GET', 'POST'])
def registro_view(request):

    if isinstance(request.user, Usuario) and request.user.is_active:
        return redirect('mi_cuenta')

    form = RegistroForm(
        request.POST if request.method == 'POST' else None
    )

    try:

        escuelas_disponibles = form.fields[
            'escuela'
        ].queryset.exists()

        if request.method == 'POST' and form.is_valid():

            registrar_estudiante(**form.cleaned_data)

            messages.success(
                request,
                'Registro exitoso. Ya puedes iniciar sesión '
                'con tu correo institucional.'
            )

            return redirect('login')

    except ValidationError as exc:

        form.add_error(None, exc)

    except DatabaseError:

        logger.exception(
            'No se pudo acceder al servicio de registro.'
        )

        form.fields['escuela'].queryset = (
            form.fields['escuela'].queryset.none()
        )

        return render(request, 'usuario/acceso.html', {
            'form': form,
            'escuelas_disponibles': False,
            'servicio_error': (
                'El servicio de registro no está disponible. '
                'Inténtalo más tarde.'
            ),
        }, status=503)

    return render(request, 'usuario/acceso.html', {
        'form': form,
        'escuelas_disponibles': escuelas_disponibles,
    })


@never_cache
@require_POST
def logout_view(request):

    logout(request)

    messages.success(
        request,
        'Sesión cerrada correctamente.'
    )

    return redirect('/')


# Acceso local de desarrollo

def _iniciar_sesion_desarrollo(request, operador):
    login(request, operador, backend='app.seguridad.UsuarioBackend')
    request.session['bibliotecario_desarrollo'] = True
    request.session.set_expiry(3600)
    return redirect('bib_inicio')


@never_cache
@require_POST
def abrir_panel_desarrollo(request):
    if not es_local(request):
        raise Http404
    operador, _ = obtener_operador_desarrollo()
    return _iniciar_sesion_desarrollo(request, operador)


@never_cache
@require_http_methods(['GET', 'POST'])
def acceso_desarrollo(request, token):
    if not es_local(request):
        raise Http404
    try:
        operador = comprobar_acceso(token, consumir=request.method == 'POST')
    except ValidationError:
        return render(request, 'usuario/acceso.html', {'vencido': True}, status=410)
    if request.method == 'POST':
        return _iniciar_sesion_desarrollo(request, operador)
    respuesta = render(request, 'usuario/acceso.html')
    respuesta['Referrer-Policy'] = 'no-referrer'
    return respuesta
