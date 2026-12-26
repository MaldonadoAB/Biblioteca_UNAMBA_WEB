
"""Restablecimiento de contraseña para el modelo de negocio Usuario."""

import hashlib
import logging

from django import forms
from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import (
    PasswordResetView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetCompleteView,
)
from django.contrib.sites.shortcuts import get_current_site
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse_lazy
from django.utils.encoding import force_str, force_bytes
from django.utils.http import (
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from app.models import Usuario
from app.seguridad import es_local, id_filtro_valido

logger = logging.getLogger(__name__)


# Formulario para solicitar la recuperación.

class SolicitudRecuperacionForm(PasswordResetForm):

    email = forms.EmailField(
        label='Correo electrónico',
        max_length=150,
        widget=forms.EmailInput(attrs={
            'class': 'formControl',
            'autocomplete': 'email',
            'placeholder': 'Ingresa tu correo',
        }),
    )

    def get_users(self, email):

        # Consultar las cuentas activas de la biblioteca.

        for usuario in Usuario.objects.filter(
            correo__iexact=email.strip(),
            estado='ACTIVO',
        ):

            if usuario.has_usable_password():
                yield usuario

    def save(
        self,
        domain_override=None,
        subject_template_name='registration/password_reset_subject.txt',
        email_template_name='registration/password_reset_email.html',
        use_https=False,
        token_generator=default_token_generator,
        from_email=None,
        request=None,
        html_email_template_name=None,
        extra_email_context=None,
    ):

        correo = self.cleaned_data['email'].strip()

        # Determinar el dominio del enlace de recuperación.

        if domain_override:

            dominio = domain_override
            nombre_sitio = 'Biblioteca UNAMBA'

        else:

            sitio = get_current_site(request)
            dominio = sitio.domain
            nombre_sitio = sitio.name

        # Generar el enlace para cada usuario válido.

        for usuario in self.get_users(correo):

            # Utilizar la clave primaria del modelo personalizado.
            # Usuario utiliza id_usuario en lugar de id.

            uid = urlsafe_base64_encode(
                force_bytes(usuario.pk)
            )

            token = token_generator.make_token(usuario)

            contexto = {
                'email': usuario.correo,
                'domain': dominio,
                'site_name': nombre_sitio,
                'uid': uid,
                'user': usuario,
                'token': token,
                'protocol': 'https' if use_https else 'http',
                **(extra_email_context or {}),
            }

            # Enviar el correo utilizando el mecanismo de Django.

            self.send_mail(
                subject_template_name,
                email_template_name,
                contexto,
                from_email,
                usuario.correo,
                html_email_template_name,
            )


# Formulario para establecer una nueva contraseña.

class NuevaPasswordForm(SetPasswordForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for nombre, campo in self.fields.items():

            campo.max_length = 1024
            campo.validators.append(MaxLengthValidator(1024))

            campo.widget.attrs.update({
                'class': 'formControl',
                'autocomplete': 'new-password',
                'maxlength': 1024,
            })

            campo.label = (
                'Nueva contraseña'
                if nombre == 'new_password1'
                else 'Confirmar nueva contraseña'
            )


# Protección de las páginas de recuperación.

class RecuperacionPrivadaMixin:

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):

        # Los enlaces en consola son únicamente para pruebas locales.

        if getattr(settings, 'EMAIL_BACKEND', '') == (
            'django.core.mail.backends.console.EmailBackend'
        ):

            if not es_local(request):
                raise Http404

        respuesta = super().dispatch(request, *args, **kwargs)

        # Permitir solicitudes del mismo origen sin desactivar CSRF.

        respuesta['Referrer-Policy'] = 'same-origin'

        return respuesta


# Solicitud del enlace de recuperación.

class SolicitarRecuperacion(
    RecuperacionPrivadaMixin,
    PasswordResetView
):

    template_name = 'usuario/recuperacion.html'
    form_class = SolicitudRecuperacionForm

    email_template_name = 'usuario/recuperacion_email.txt'
    subject_template_name = 'usuario/recuperacion_asunto.txt'

    success_url = reverse_lazy('password_reset_done')

    extra_context = {
        'paso': 'solicitar'
    }

    def form_valid(self, form):

        correo = form.cleaned_data['email'].strip().lower()

        host_publico = getattr(
            settings,
            'PASSWORD_RESET_PUBLIC_HOST',
            ''
        )

        if not host_publico:

            logger.error(
                'Falta configurar PASSWORD_RESET_PUBLIC_HOST.'
            )

            form.add_error(
                None,
                'La recuperación no está disponible por el momento.'
            )

            return self.form_invalid(form)

        # Controlar la cantidad de solicitudes.

        huella = hashlib.sha256(
            correo.encode()
        ).hexdigest()

        ip = self.request.META.get('REMOTE_ADDR', '')

        ip_clave = (
            'recuperacion:ip:'
            + hashlib.sha256(ip.encode()).hexdigest()
        )

        if cache.add(ip_clave, 1, timeout=600):

            cantidad = 1

        else:

            try:
                cantidad = cache.incr(ip_clave)

            except ValueError:
                cache.add(ip_clave, 1, timeout=600)
                cantidad = 1

        if cantidad > 10 or not cache.add(
            'recuperacion:correo:' + huella,
            True,
            timeout=60
        ):

            return HttpResponseRedirect(
                self.get_success_url()
            )

        # Generar y enviar el enlace de recuperación.

        form.save(
            request=self.request,
            use_https=(
                not settings.DEBUG
                or self.request.is_secure()
            ),
            domain_override=host_publico,
            token_generator=self.token_generator,
            from_email=self.from_email,
            email_template_name=self.email_template_name,
            subject_template_name=self.subject_template_name,
        )

        # No revelar si un correo existe o no en la base de datos.

        return HttpResponseRedirect(
            self.get_success_url()
        )


# Confirmación del envío de la solicitud.

class RecuperacionEnviada(
    RecuperacionPrivadaMixin,
    PasswordResetDoneView
):

    template_name = 'usuario/recuperacion.html'

    extra_context = {
        'paso': 'enviado'
    }


# Validar el enlace y guardar la nueva contraseña.

class ConfirmarRecuperacion(
    RecuperacionPrivadaMixin,
    PasswordResetConfirmView
):

    template_name = 'usuario/recuperacion.html'

    form_class = NuevaPasswordForm

    success_url = reverse_lazy(
        'password_reset_complete'
    )

    post_reset_login = False

    extra_context = {
        'paso': 'confirmar'
    }

    def get_user(self, uidb64):

        try:

            uid = force_str(
                urlsafe_base64_decode(uidb64)
            )

            if not id_filtro_valido(uid):
                return None

            usuario = Usuario.objects.get(
                pk=uid,
                estado='ACTIVO'
            )

            if usuario.has_usable_password():
                return usuario

            return None

        except (
            TypeError,
            ValueError,
            OverflowError,
            ValidationError,
            Usuario.DoesNotExist
        ):

            return None


# Confirmación final del cambio de contraseña.

class RecuperacionCompleta(
    RecuperacionPrivadaMixin,
    PasswordResetCompleteView
):

    template_name = 'usuario/recuperacion.html'

    extra_context = {
        'paso': 'completo'
    }
