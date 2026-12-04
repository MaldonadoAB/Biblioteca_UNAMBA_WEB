"""Pruebas aisladas: no crean BD ni escriben en MySQL.

Se sustituyen las consultas ORM por dobles y se usan sesiones en caché solo
durante estas pruebas. La persistencia real exige autorización independiente.
"""
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.contrib.auth.models import AnonymousUser, User
from django.contrib.auth.signals import user_logged_in
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, IntegrityError, models
from django.http import HttpResponse
from django.test import Client, RequestFactory, SimpleTestCase, override_settings
from django.urls import reverse

from app.backends import UsuarioBackend
from app.decorators import usuario_required
from app.forms import RegistroForm
from app.models import EscuelaProfesional, LibroEscuelaProfesional, Usuario
from app.services.usuario_service import registrar_estudiante, validar_datos_estudiante


def escuela():
    return EscuelaProfesional(id_escuela=1, nombre='Escuela de prueba', estado=True)


def datos_registro():
    return dict(
        codigo_estudiante='654321', nombres='Estudiante', apellidos='Prueba',
        correo='654321@unamba.edu.pe', escuela=escuela(),
        password='Cedro!Luna_8742', password_confirmacion='Cedro!Luna_8742',
    )


class RegistroServiceTests(SimpleTestCase):
    def setUp(self):
        self.enterContext(patch('app.services.usuario_service.validar_captura', return_value=b'jpeg-validado'))
        self.school_get = self.enterContext(patch.object(
            EscuelaProfesional.objects, 'get', return_value=escuela()
        ))
        self.users_filter = self.enterContext(patch.object(Usuario.objects, 'filter'))
        self.users_filter.return_value.exists.return_value = False
        self.enterContext(patch(
            'app.services.usuario_service.transaction.atomic', side_effect=nullcontext
        ))
        lock = self.enterContext(patch.object(EscuelaProfesional.objects, 'select_for_update'))
        lock.return_value.get.return_value = escuela()
        self.save = self.enterContext(patch.object(Usuario, 'save', autospec=True))

    def test_registro_hash_y_rol_fijo(self):
        usuario = registrar_estudiante(**datos_registro())
        self.assertEqual(usuario.rol, 'ESTUDIANTE')
        self.assertEqual(usuario.estado, 'ACTIVO')
        self.assertEqual(usuario.id_escuela_id, 1)
        self.assertNotEqual(usuario.password, datos_registro()['password'])
        self.assertEqual(identify_hasher(usuario.password).algorithm, 'pbkdf2_sha256')
        self.assertTrue(check_password(datos_registro()['password'], usuario.password))
        self.save.assert_called_once_with(usuario, force_insert=True)

    def test_campos_y_correo_institucional(self):
        invalidos = [
            {'codigo_estudiante': '12345'}, {'codigo_estudiante': 'ABCDEF'},
            {'codigo_estudiante': '１２３４５６'}, {'nombres': ''}, {'apellidos': ''},
            {'nombres': 'a' * 101}, {'correo': 'sin-correo'},
            {'correo': '654321@externo.edu.pe'}, {'correo': '123456@unamba.edu.pe'},
            {'password_confirmacion': 'otra'}, {'password': '', 'password_confirmacion': ''},
            {'password': '12345678', 'password_confirmacion': '12345678'},
            {'password': 'abc', 'password_confirmacion': 'abc'},
        ]
        for cambio in invalidos:
            with self.subTest(campos=tuple(cambio)):
                with self.assertRaises(ValidationError):
                    validar_datos_estudiante(**(datos_registro() | cambio))
        self.save.assert_not_called()

    def test_escuela_debe_existir_y_estar_activa(self):
        self.school_get.side_effect = EscuelaProfesional.DoesNotExist
        with self.assertRaisesMessage(ValidationError, 'existente y activa'):
            validar_datos_estudiante(**datos_registro())
        self.school_get.assert_called_with(pk=1, estado=True)

    def test_duplicados_codigo_y_correo(self):
        for resultados in ([True, False], [False, True]):
            with self.subTest(resultados=resultados):
                self.users_filter.return_value.exists.side_effect = resultados
                with self.assertRaises(ValidationError):
                    registrar_estudiante(**datos_registro())
        self.save.assert_not_called()

    def test_duplicado_concurrente(self):
        self.save.side_effect = IntegrityError(1062, 'duplicate')
        with self.assertRaisesMessage(ValidationError, 'ya está registrado'):
            registrar_estudiante(**datos_registro())

    def test_publico_no_puede_asignar_rol(self):
        with self.assertRaises(TypeError):
            registrar_estudiante(**datos_registro(), rol='BIBLIOTECARIO')
        self.save.assert_not_called()

    def test_formulario_no_devuelve_contrasenas_en_html(self):
        form = RegistroForm(data={**datos_registro(), 'foto_registro': 'foto',
                                  'captura_token': 'token', 'consentimiento_facial': True})
        with patch('django.db.models.query.QuerySet.get', return_value=escuela()):
            self.assertNotIn(datos_registro()['password'], str(form['password']))
            self.assertNotIn(datos_registro()['password'], str(form['password_confirmacion']))


class BackendTests(SimpleTestCase):
    def setUp(self):
        self.user = Usuario(
            id_usuario=99, correo='654321@unamba.edu.pe',
            password=make_password('Cedro!Luna_8742'), estado='ACTIVO',
        )
        self.get = self.enterContext(patch.object(Usuario.objects, 'get', return_value=self.user))
        self.backend = UsuarioBackend()

    def test_login_correcto_incorrecto_inactivo(self):
        self.assertIs(self.backend.authenticate(None, correo=self.user.correo, password='Cedro!Luna_8742'), self.user)
        self.assertIsNone(self.backend.authenticate(None, correo=self.user.correo, password='incorrecta'))
        self.user.estado = 'INACTIVO'
        self.assertIsNone(self.backend.authenticate(None, correo=self.user.correo, password='Cedro!Luna_8742'))

    def test_inexistente_ejecuta_hasher(self):
        self.get.side_effect = Usuario.DoesNotExist
        with patch('app.backends.make_password') as hasher:
            self.assertIsNone(self.backend.authenticate(None, correo='000000@unamba.edu.pe', password='no'))
            hasher.assert_called_once_with('no')

    def test_no_interfiere_con_username_del_admin(self):
        self.assertIsNone(self.backend.authenticate(None, password='no'))
        self.get.assert_not_called()

    def test_sesion_rechaza_usuario_desactivado_o_eliminado(self):
        self.get.side_effect = Usuario.DoesNotExist
        self.assertIsNone(self.backend.get_user(99))
        self.get.assert_called_once_with(pk=99, estado='ACTIVO')


@override_settings(
    ALLOWED_HOSTS=['testserver'],
    SESSION_ENGINE='django.contrib.sessions.backends.cache',
    SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False,
    SECURE_SSL_REDIRECT=False,
)
class FlujoHTTPTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        # El login sigue real; el nuevo panel consulta datos de negocio aparte.
        self.enterContext(patch('app.services.estudiante_service.resumen_estudiante', return_value={}))
        self.enterContext(patch('app.services.estudiante_service.avisos_estudiante', return_value=[]))
        self.client = Client(enforce_csrf_checks=True)
        self.user = Usuario(
            id_usuario=42, codigo_estudiante='654321', nombres='Estudiante',
            apellidos='Prueba', correo='654321@unamba.edu.pe', estado='ACTIVO',
            password=make_password('Cedro!Luna_8742'), rol='ESTUDIANTE',
        )
        self.get = self.enterContext(patch.object(Usuario.objects, 'get', return_value=self.user))

    def token(self):
        self.client.get(reverse('login'))
        return self.client.cookies['csrftoken'].value

    def iniciar(self, **extra):
        return self.client.post(reverse('login'), {
            'email': self.user.correo, 'password': 'Cedro!Luna_8742',
            'csrfmiddlewaretoken': self.token(), **extra,
        })

    def test_rutas_publicas_y_registro_sin_escuelas(self):
        for name in ['inicio', 'login']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        with patch.object(EscuelaProfesional.objects, 'filter', return_value=EscuelaProfesional.objects.none()):
            response = self.client.get(reverse('registro'))
        self.assertContains(response, 'registro requiere una escuela')
        self.assertContains(response, 'disabled')

    def test_login_sesion_y_logout_csrf(self):
        response = self.iniciar()
        self.assertRedirects(response, reverse('mi_cuenta'), fetch_redirect_response=False)
        session = self.client.session
        self.assertEqual(session[SESSION_KEY], '42')
        self.assertEqual(session[BACKEND_SESSION_KEY], 'app.backends.UsuarioBackend')
        self.assertEqual(session[HASH_SESSION_KEY], self.user.get_session_auth_hash())
        self.assertTrue(session.get_expire_at_browser_close())
        response = self.client.get(reverse('mi_cuenta'))
        self.assertContains(response, 'Cerrar sesión')
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertEqual(self.client.post(reverse('logout')).status_code, 403)
        response = self.client.post(reverse('logout'), {'csrfmiddlewaretoken': self.client.cookies['csrftoken'].value})
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(self.client.get(reverse('mi_cuenta')).status_code, 302)

    def test_recordarme(self):
        self.assertEqual(self.iniciar(remember='on').status_code, 302)
        self.assertFalse(self.client.session.get_expire_at_browser_close())
        self.assertLessEqual(self.client.session.get_expiry_age(), 14 * 24 * 60 * 60)

    def test_no_acepta_redireccion_externa(self):
        response = self.iniciar(next='https://externo.example/')
        self.assertEqual(response['Location'], reverse('mi_cuenta'))

    def test_login_y_registro_exigen_csrf(self):
        for name in ['login', 'registro']:
            self.assertEqual(self.client.post(reverse(name), {}).status_code, 403)

    def test_mensaje_identico_para_errores_de_credenciales(self):
        token = self.token()
        def attempt():
            return self.client.post(reverse('login'), {
                'email': '654321@unamba.edu.pe', 'password': 'incorrecta',
                'csrfmiddlewaretoken': token,
            })
        incorrecta = attempt()
        self.user.estado = 'INACTIVO'
        inactiva = attempt()
        self.get.side_effect = Usuario.DoesNotExist
        inexistente = attempt()
        for response in [incorrecta, inactiva, inexistente]:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(list(response.context['form'].non_field_errors()),
                             ['Correo o contraseña incorrectos.'])
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_sesion_invalida_si_cambia_password(self):
        self.iniciar()
        self.user.password = make_password('OtraClave!8742')
        self.assertEqual(self.client.get(reverse('mi_cuenta')).status_code, 302)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_usuario_no_recibe_permisos_admin(self):
        self.iniciar()
        self.assertEqual(self.client.get('/admin/').status_code, 302)
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.has_perm('app.change_usuario'))

    def test_login_no_intenta_escribir_last_login(self):
        with patch.object(Usuario, 'save') as save:
            user_logged_in.send(sender=Usuario, request=RequestFactory().get('/'), user=self.user)
            save.assert_not_called()

    def test_admin_conserva_senal_last_login(self):
        admin = User(username='admin')
        with patch.object(User, 'save') as save:
            user_logged_in.send(sender=User, request=RequestFactory().get('/admin/'), user=admin)
            save.assert_called_once_with(update_fields=['last_login'])

    def test_registro_redirige_y_confirma(self):
        token = self.token()
        with patch('app.views.usuario_view.RegistroForm') as form_class:
            form = form_class.return_value
            form.fields.__getitem__.return_value.queryset.exists.return_value = True
            form.is_valid.return_value = True
            form.cleaned_data = datos_registro()
            with patch('app.views.usuario_view.registrar_estudiante', return_value=self.user) as register:
                response = self.client.post(reverse('registro'), {'csrfmiddlewaretoken': token})
        register.assert_called_once_with(**datos_registro())
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertContains(self.client.get(reverse('login')), 'Registro exitoso')

    def test_bd_no_disponible_muestra_error_controlado(self):
        token = self.token()
        self.get.side_effect = DatabaseError('unavailable')
        with self.assertLogs('app.views.usuario_view', level='ERROR'):
            response = self.client.post(reverse('login'), {
                'email': '654321@unamba.edu.pe', 'password': 'x',
                'csrfmiddlewaretoken': token,
            })
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, 'no está disponible', status_code=503)

    def test_registro_bd_no_disponible_en_get_y_post(self):
        token = self.token()
        for method in ['get', 'post']:
            with self.subTest(method=method):
                with patch('django.db.models.query.QuerySet.exists', side_effect=DatabaseError('unavailable')):
                    with self.assertLogs('app.views.usuario_view', level='ERROR'):
                        response = getattr(self.client, method)(reverse('registro'), {
                            'csrfmiddlewaretoken': token,
                        })
                self.assertContains(response, 'no está disponible', status_code=503)

    def test_formulario_servicio_y_login_con_nuevo_hash(self):
        # Formulario, foto firmada, JPEG para LONGBLOB y login, sin escribir en BD.
        from django.db.models.query import QuerySet
        from .test_facial import certificado, imagen_prueba
        import cv2
        import numpy as np

        token = self.token()
        foto = imagen_prueba()
        nuevos = []

        def guardar(usuario, **kwargs):
            usuario.pk = 42
            nuevos.append(usuario)

        def existe(queryset):
            return queryset.model is EscuelaProfesional

        with patch.object(QuerySet, 'exists', autospec=True, side_effect=existe):
            with patch.object(QuerySet, 'get', return_value=escuela()):
                with patch('app.services.usuario_service.transaction.atomic', side_effect=nullcontext):
                    with patch.object(Usuario, 'save', autospec=True, side_effect=guardar):
                        with patch('app.reconocimiento_facial.deteccion.detectar_rostros', return_value=[(220, 140, 200, 200)]):
                            response = self.client.post(reverse('registro'), {
                                **datos_registro(), 'escuela': '1', 'csrfmiddlewaretoken': token,
                                'foto_registro': foto, 'captura_token': certificado(foto),
                                'consentimiento_facial': True,
                            })
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertEqual(len(nuevos), 1)
        self.user = nuevos[0]
        self.assertTrue(self.user.foto_registro.startswith(b'\xff\xd8'))
        imagen = cv2.imdecode(np.frombuffer(self.user.foto_registro, np.uint8), cv2.IMREAD_COLOR)
        self.assertEqual(imagen.shape, (480, 640, 3))
        self.get.return_value = self.user
        self.assertEqual(self.iniciar().status_code, 302)
        self.assertEqual(self.client.get(reverse('mi_cuenta')).status_code, 200)


class ArquitecturaYPermisosTests(SimpleTestCase):
    def test_tablas_no_administradas_y_sin_columnas_inventadas(self):
        business_models = list(apps.get_app_config('app').get_models())
        self.assertEqual(len(business_models), 11)
        self.assertTrue(all(not model._meta.managed for model in business_models))
        self.assertNotIn('last_login', [f.name for f in Usuario._meta.fields])
        self.assertIsInstance(LibroEscuelaProfesional._meta.pk, models.CompositePrimaryKey)
        self.assertEqual([f.column for f in LibroEscuelaProfesional._meta.pk.fields], ['id_libro', 'id_escuela'])
        self.assertFalse(Path('app/urls.py').exists())
        self.assertFalse(Path('app/models.py').exists())

    def test_permisos_de_bibliotecario_y_separacion_del_admin(self):
        protected = usuario_required(rol='BIBLIOTECARIO')(lambda request: HttpResponse('ok'))
        request = RequestFactory().get('/privado/')
        request.user = Usuario(rol='ESTUDIANTE', estado='ACTIVO')
        with self.assertRaises(PermissionDenied):
            protected(request)
        request.user.rol = 'BIBLIOTECARIO'
        self.assertEqual(protected(request).status_code, 200)
        request.user = AnonymousUser()
        self.assertEqual(protected(request).status_code, 302)
        request.user = User(username='admin', is_staff=True)
        with self.assertRaises(PermissionDenied):
            protected(request)
