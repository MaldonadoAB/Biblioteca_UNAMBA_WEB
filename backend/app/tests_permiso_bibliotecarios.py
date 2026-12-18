"""Pruebas del permiso de registro; no crean ni consultan usuarios reales."""
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from app.forms.usuario_form import RegistroBibliotecarioForm
from app.models import Usuario
from app.seguridad import administrador_biblioteca_required


class PermisoRegistroBibliotecariosTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.vista = administrador_biblioteca_required(lambda request: HttpResponse('ok'))

    def solicitud(self, rol='BIBLIOTECARIO', es_admin=False, estado='ACTIVO', desarrollo=False):
        request = self.factory.get('/bibliotecario/registrar-bibliotecario/')
        request.user = Usuario(id_usuario=1, rol=rol, es_admin=es_admin, estado=estado)
        request.session = {'bibliotecario_desarrollo': True} if desarrollo else {}
        return request

    def test_bibliotecario_autorizado(self):
        self.assertEqual(self.vista(self.solicitud(es_admin=True)).status_code, 200)

    def test_bibliotecario_normal(self):
        with self.assertRaises(PermissionDenied):
            self.vista(self.solicitud())

    def test_estudiante_no_autorizado(self):
        with self.assertRaises(PermissionDenied):
            self.vista(self.solicitud(rol='ESTUDIANTE', es_admin=True))

    def test_cuenta_inactiva(self):
        with self.assertRaises(PermissionDenied):
            self.vista(self.solicitud(es_admin=True, estado='INACTIVO'))

    def test_acceso_local_no_concede_permiso(self):
        with self.assertRaises(PermissionDenied):
            self.vista(self.solicitud(es_admin=True, desarrollo=True))

    def test_formulario_no_permite_asignar_privilegios(self):
        formulario = RegistroBibliotecarioForm({
            'nombres': 'Persona', 'apellidos': 'Prueba', 'correo': 'personal@example.com',
            'password': 'EjemploSeguro!125', 'password_confirmacion': 'EjemploSeguro!125',
            'es_admin': '1', 'rol': 'ADMIN',
        })
        self.assertTrue(formulario.is_valid())
        self.assertNotIn('es_admin', formulario.cleaned_data)
        self.assertNotIn('rol', formulario.cleaned_data)

    def test_contrasenas_distintas(self):
        formulario = RegistroBibliotecarioForm({
            'nombres': 'Persona', 'apellidos': 'Prueba', 'correo': 'personal@example.com',
            'password': 'EjemploSeguro!125', 'password_confirmacion': 'OtraClave!456',
        })
        self.assertFalse(formulario.is_valid())
        self.assertIn('password_confirmacion', formulario.errors)
