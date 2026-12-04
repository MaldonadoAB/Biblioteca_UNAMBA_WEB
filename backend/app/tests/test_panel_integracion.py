"""Integración de servicios con dobles del ORM, sin escrituras en MySQL."""
import hashlib
from datetime import date, timedelta
from unittest.mock import Mock, patch

from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.core.paginator import Paginator
from django.template.loader import get_template
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.utils import timezone

from app.forms.prestamo_form import FechaLocalField
from app.models import (
    Categoria, Devolucion, Ejemplar, EscuelaProfesional, Libro,
    LibroEscuelaProfesional, MovimientoInventario, Prestamo, Reserva, Usuario,
)
from app.services import desarrollo_service, libro_service, panel_service, prestamo_service


class LibroIntegracionTests(SimpleTestCase):
    def setUp(self):
        self.enterContext(patch.object(transaction.Atomic, '__enter__', return_value=None))
        self.enterContext(patch.object(transaction.Atomic, '__exit__', return_value=False))
        self.operador = Usuario(pk=9, rol='BIBLIOTECARIO', estado='ACTIVO')
        self.categoria = Categoria(pk=2, nombre='Ciencia', estado=True)
        self.libro = Libro(pk=8, id_categoria=self.categoria, imagen_portada=b'anterior')
        self.enterContext(patch.object(Libro.objects, 'select_for_update')).return_value.get.return_value = self.libro

        def guardar(instancia, **kwargs):
            if instancia.pk is None:
                instancia.pk = 8

        self.enterContext(patch.object(Libro, 'save', autospec=True, side_effect=guardar))
        self.relaciones = self.enterContext(patch.object(LibroEscuelaProfesional.objects, 'filter'))
        self.relaciones.return_value.values_list.return_value = []
        self.crear_relacion = self.enterContext(patch.object(LibroEscuelaProfesional.objects, 'create'))
        self.escuelas = self.enterContext(patch.object(EscuelaProfesional.objects, 'filter'))
        self.escuelas.return_value.count.return_value = 1
        self.altas = self.enterContext(patch('app.services.libro_service.agregar_ejemplares'))
        self.datos = {
            'titulo': 'Física', 'autor': 'Autora', 'isbn': None,
            'id_categoria': self.categoria, 'editorial': 'UNAMBA',
            'anio_publicacion': 2026, 'descripcion': 'Texto',
            'portada': b'jpeg-validado', 'escuelas': [EscuelaProfesional(pk=3)],
            'cantidad_ejemplares': 3, 'ubicacion': 'Estante A',
        }

    def test_alta_integra_portada_escuelas_y_ejemplares(self):
        libro = libro_service.guardar_libro(self.datos, self.operador)
        self.assertEqual(libro.imagen_portada, b'jpeg-validado')
        self.assertEqual(libro.titulo, 'Física')
        self.crear_relacion.assert_called_once_with(id_libro=libro, id_escuela_id=3)
        self.altas.assert_called_once_with(8, 3, 'Estante A', self.operador)

    def test_edicion_conserva_portada_y_asociacion_inactiva_existente(self):
        self.categoria.estado = False
        self.relaciones.return_value.values_list.return_value = [3]
        self.escuelas.return_value.count.return_value = 0
        self.datos['portada'] = None
        libro = libro_service.guardar_libro(self.datos, self.operador, pk=8)
        self.assertEqual(libro.imagen_portada, b'anterior')
        self.crear_relacion.assert_not_called()
        self.altas.assert_not_called()

    def test_no_admite_nueva_asociacion_con_escuela_inactiva(self):
        self.escuelas.return_value.count.return_value = 0
        with self.assertRaises(ValidationError):
            libro_service.guardar_libro(self.datos, self.operador)
        self.crear_relacion.assert_not_called()
        self.altas.assert_not_called()

    def test_no_admite_categoria_inactiva_en_un_libro_nuevo(self):
        self.categoria.estado = False
        with self.assertRaises(ValidationError):
            libro_service.guardar_libro(self.datos, self.operador)
        self.altas.assert_not_called()


class RecojoIntegracionTests(SimpleTestCase):
    def setUp(self):
        self.operador = Usuario(pk=9, rol='BIBLIOTECARIO', estado='ACTIVO', foto_registro=b'operador')
        self.estudiante = Usuario(pk=10, rol='ESTUDIANTE', estado='ACTIVO', foto_registro=b'estudiante')
        self.reserva = Reserva(pk=4, id_usuario=self.estudiante, estado='PENDIENTE',
            fecha_limite_recojo=timezone.now()+timedelta(hours=2))
        self.enterContext(patch.object(Reserva.objects, 'select_related')).return_value.get.return_value = self.reserva
        self.cache = self.enterContext(patch('app.services.prestamo_service.cache'))
        self.cache.add.return_value = True
        self.comparar = self.enterContext(patch('app.services.prestamo_service.comparar_fotografias'))
        self.atender = self.enterContext(patch('app.services.prestamo_service.atender_reserva'))

    def validar(self, consentimiento=True):
        return prestamo_service.validar_recojo(4, self.operador, timezone.now()+timedelta(days=7),
            '', 'captura', 'firma', consentimiento)

    def test_compara_con_estudiante_y_entrega_huella_al_guardado(self):
        with patch('app.services.prestamo_service.validar_captura', return_value=b'actual'):
            self.validar()
        self.comparar.assert_called_once_with(b'estudiante', b'actual')
        self.assertEqual(self.atender.call_args.args[-1], hashlib.sha256(b'estudiante').hexdigest())
        self.cache.delete.assert_called_once()

    def test_sin_consentimiento_no_compara_ni_registra(self):
        with self.assertRaises(ValidationError):
            self.validar(consentimiento=False)
        self.comparar.assert_not_called()
        self.atender.assert_not_called()
        self.cache.delete.assert_called_once()

    def test_peticion_simultanea_no_inicia_segunda_comparacion(self):
        self.cache.add.return_value = False
        with self.assertRaisesMessage(ValidationError, 'Hay otra validación en curso.'):
            self.validar()
        self.comparar.assert_not_called()
        self.cache.delete.assert_not_called()


@override_settings(DEBUG=True)
class AccesoDesarrolloIntegracionTests(SimpleTestCase):
    def setUp(self):
        self.enterContext(patch.object(transaction.Atomic, '__enter__', return_value=None))
        self.enterContext(patch.object(transaction.Atomic, '__exit__', return_value=False))
        self.operador = Usuario(pk=9, rol='BIBLIOTECARIO', estado='ACTIVO')
        self.token = signing.dumps({'sesion': 'sesion-temporal', 'nonce': 'nonce-unico'}, salt=desarrollo_service.SALT)
        self.sesiones = self.enterContext(patch.object(desarrollo_service.Session.objects, 'select_for_update'))
        self.sesion = self.sesiones.return_value.get.return_value
        self.sesion.get_decoded.return_value = {'operador_desarrollo': 9, 'nonce': 'nonce-unico'}
        self.enterContext(patch.object(Usuario.objects, 'get', return_value=self.operador))

    def test_consumo_elimina_token_y_rechaza_reutilizacion(self):
        self.assertIs(desarrollo_service.comprobar_acceso(self.token, consumir=True), self.operador)
        self.sesion.delete.assert_called_once()
        self.sesiones.return_value.get.side_effect = desarrollo_service.Session.DoesNotExist
        with self.assertRaises(ValidationError):
            desarrollo_service.comprobar_acceso(self.token, consumir=True)

    def test_firma_vencida_no_consulta_sesion(self):
        with patch('django.core.signing.time.time', return_value=timezone.now().timestamp()+400):
            with self.assertRaises(ValidationError):
                desarrollo_service.comprobar_acceso(self.token, consumir=True)
        self.sesiones.assert_not_called()

    def test_nonce_distinto_rechaza_sin_consumir(self):
        self.sesion.get_decoded.return_value['nonce'] = 'otro'
        with self.assertRaises(ValidationError):
            desarrollo_service.comprobar_acceso(self.token, consumir=True)
        self.sesion.delete.assert_not_called()


class PeriodoTests(SimpleTestCase):
    def test_fecha_de_formulario_y_limites_corresponden_a_lima(self):
        fecha = FechaLocalField().clean('2026-05-02T12:00')
        self.assertEqual(fecha.utcoffset(), timedelta(hours=-5))
        qs = Mock()
        panel_service.filtrar_periodo(qs, 'fecha_prestamo', date(2026, 5, 2), date(2026, 5, 2))
        inicio = qs.filter.call_args.kwargs['fecha_prestamo__gte']
        fin = qs.filter.return_value.filter.call_args.kwargs['fecha_prestamo__lt']
        self.assertEqual(inicio.hour, 0)
        self.assertEqual(inicio.utcoffset(), timedelta(hours=-5))
        self.assertEqual(fin-inicio, timedelta(days=1))


class PantallasConRegistrosTests(SimpleTestCase):
    def test_listados_con_datos_y_sin_exponer_claves_o_fotos(self):
        """Revisar las ramas con registros, aunque la BD local aún no tenga libros."""
        ahora = timezone.now()
        operador = Usuario(pk=9, nombres='Operador', rol='BIBLIOTECARIO', estado='ACTIVO')
        alumno = Usuario(pk=10, nombres='Estudiante', apellidos='Prueba', codigo_estudiante='123456',
            correo='123456@unamba.edu.pe', password='CLAVE_PRIVADA', foto_registro=b'FOTO_BIOMETRICA')
        categoria = Categoria(pk=2, nombre='Ciencia', estado=True)
        libro = Libro(pk=3, titulo='Física', autor='Autora', id_categoria=categoria, imagen_portada=b'JPEG')
        libro.total_ejemplares = 1
        libro._prefetched_objects_cache = {'libroescuelaprofesional_set': []}
        copia = Ejemplar(pk=4, id_libro=libro, codigo_inventario='UNAMBA-PRUEBA', ubicacion='A1')
        reserva = Reserva(pk=5, id_usuario=alumno, id_ejemplar=copia, estado='PENDIENTE',
            fecha_reserva=ahora, fecha_limite_recojo=ahora+timedelta(days=1))
        reserva.estado_actual = 'PENDIENTE'
        prestamo = Prestamo(pk=6, id_reserva=reserva, id_bibliotecario=operador, estado='ACTIVO',
            fecha_prestamo=ahora, fecha_vencimiento=ahora+timedelta(days=7))
        prestamo.estado_actual = 'ACTIVO'
        devolucion = Devolucion(pk=7, id_prestamo=prestamo, id_bibliotecario=operador,
            condicion_libro='BUENO', fecha_devolucion=ahora)
        movimiento = MovimientoInventario(pk=8, id_ejemplar=copia, id_usuario_operador=operador,
            estado_anterior='RESERVADO', estado_nuevo='PRESTADO', motivo='PRESTAMO', fecha_movimiento=ahora)
        request = RequestFactory().get('/bibliotecario/')
        request.user = operador
        request.session = {}
        pantallas = {
            'categorias': ([categoria], {}, 'Ciencia'),
            'libros': ([libro], {'categorias': [], 'escuelas': []}, 'Física'),
            'ejemplares': ([copia], {}, 'UNAMBA-PRUEBA'),
            'reservas': ([reserva], {}, '123456'),
            'prestamos': ([prestamo], {}, '123456'),
            'devoluciones': ([devolucion], {}, 'Física'),
            'usuarios': ([alumno], {'escuelas': []}, '123456'),
            'inventario': ([copia], {'movimientos': [movimiento]}, 'PRESTAMO'),
            'detalle_usuario': ([], {'alumno': alumno, 'reservas': [reserva], 'prestamos': [prestamo]}, '123456'),
            'detalle_libro': ([], {'libro': libro, 'ejemplares': [copia]}, 'Física'),
        }
        for nombre, (filas, contexto, esperado) in pantallas.items():
            with self.subTest(pantalla=nombre):
                contexto = {'titulo': nombre, 'modulo': nombre, 'pagina': Paginator(filas, 20).page(1), **contexto}
                html = get_template(f'bibliotecario/{nombre}.html').render(contexto, request)
                self.assertIn(esperado, html)
                self.assertNotIn('CLAVE_PRIVADA', html)
                self.assertNotIn('FOTO_BIOMETRICA', html)
