"""Pruebas del panel sin crear BD de prueba ni escribir datos reales."""
import hashlib
from datetime import timedelta
from io import StringIO
from unittest.mock import patch
import cv2
import numpy as np
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import transaction
from django.test import Client, SimpleTestCase, override_settings
from django.urls import get_resolver, reverse
from django.utils import timezone
from app.models import Categoria, Devolucion, Ejemplar, Libro, MovimientoInventario, Prestamo, Reserva, Usuario, ValidacionFacial
from app.services import categoria_service, devolucion_service, inventario_service, prestamo_service, reserva_service
from app.services.imagen_service import preparar_portada


class OperacionesTests(SimpleTestCase):
    def setUp(self):
        self.enterContext(patch.object(transaction.Atomic, '__enter__', return_value=None))
        self.enterContext(patch.object(transaction.Atomic, '__exit__', return_value=False))
        self.operador = Usuario(pk=9, rol='BIBLIOTECARIO', estado='ACTIVO')
        self.alumno = Usuario(pk=10, rol='ESTUDIANTE', estado='ACTIVO', foto_registro=b'foto')
        self.libro = Libro(pk=2, titulo='Libro de prueba', estado=True)
        self.copia = Ejemplar(pk=3, id_libro=self.libro, estado='RESERVADO', codigo_inventario='PRUEBA')
        self.reserva = Reserva(pk=4, id_usuario=self.alumno, id_ejemplar=self.copia, estado='PENDIENTE', fecha_limite_recojo=timezone.now()+timedelta(hours=24))
        self.prestamo = Prestamo(pk=5, id_reserva=self.reserva, id_bibliotecario=self.operador, estado='ACTIVO', fecha_vencimiento=timezone.now()+timedelta(days=7))
        for model in (Libro, Ejemplar, Reserva, Prestamo, Usuario, Categoria):
            self.enterContext(patch.object(model, 'save', autospec=True))
        self.stock_get = self.enterContext(patch.object(Ejemplar.objects, 'select_for_update'))
        self.stock_get.return_value.get.return_value = self.copia
        self.stock_get.return_value.select_related.return_value.get.return_value = self.copia
        self.reserve_get = self.enterContext(patch.object(Reserva.objects, 'select_for_update'))
        self.reserve_get.return_value.get.return_value = self.reserva
        self.user_get = self.enterContext(patch.object(Usuario.objects, 'select_for_update'))
        self.user_get.return_value.get.return_value = self.alumno
        self.loan_get = self.enterContext(patch.object(Prestamo.objects, 'select_for_update'))
        self.loan_get.return_value.get.return_value = self.prestamo
        self.enterContext(patch.object(Reserva.objects, 'values_list')).return_value.get.return_value = 3
        self.enterContext(patch.object(Prestamo.objects, 'values_list')).return_value.get.return_value = 3
        self.loan_filter = self.enterContext(patch.object(Prestamo.objects, 'filter'))
        self.loan_filter.return_value.exists.return_value = False
        self.loan_filter.return_value.exclude.return_value.exists.return_value = False
        self.reserve_filter = self.enterContext(patch.object(Reserva.objects, 'filter'))
        self.reserve_filter.return_value.exists.return_value = False
        self.reserve_filter.return_value.exclude.return_value.exists.return_value = False
        self.return_filter = self.enterContext(patch.object(Devolucion.objects, 'filter'))
        self.return_filter.return_value.exists.return_value = False
        self.movimiento = self.enterContext(patch.object(MovimientoInventario.objects, 'create'))
        self.evidencia = self.enterContext(patch.object(ValidacionFacial.objects, 'create'))
        self.loan_create = self.enterContext(patch.object(Prestamo.objects, 'create', return_value=self.prestamo))
        self.return_create = self.enterContext(patch.object(Devolucion.objects, 'create'))

    def atender(self, **cambios):
        datos = dict(pk=4, operador=self.operador, fecha_vencimiento=timezone.now()+timedelta(days=7),
            observacion='', resultado={'verified': True, 'distance': .12, 'threshold': .3, 'model': 'Facenet512'},
            huella_foto=hashlib.sha256(b'foto').hexdigest())
        return prestamo_service.atender_reserva(**(datos | cambios))

    def test_prestamo_valido_actualiza_todas_las_entidades(self):
        self.assertIs(self.atender(), self.prestamo)
        self.assertEqual(self.reserva.estado, 'ATENDIDA')
        self.assertEqual(self.copia.estado, 'PRESTADO')
        self.assertEqual(self.evidencia.call_args.kwargs['resultado'], 'COINCIDE')
        self.assertEqual(self.movimiento.call_args.kwargs['motivo'], 'PRESTAMO')
        self.loan_create.assert_called_once()

    def test_rostro_diferente_guarda_evidencia_sin_prestamo(self):
        self.assertIsNone(self.atender(resultado={'verified':False,'distance':.8,'threshold':.3}))
        self.loan_create.assert_not_called()
        self.assertEqual(self.copia.estado, 'RESERVADO')
        self.assertEqual(self.evidencia.call_args.kwargs['resultado'], 'NO_COINCIDE')

    def test_reserva_vencida_o_atendida_rechaza_prestamo(self):
        for estado, fecha in [('PENDIENTE',timezone.now()-timedelta(minutes=1)),('ATENDIDA',timezone.now()+timedelta(days=1))]:
            self.reserva.estado,self.reserva.fecha_limite_recojo=estado,fecha
            with self.assertRaises(ValidationError): self.atender()
        self.loan_create.assert_not_called()

    def test_foto_cambiada_y_cuenta_inactiva_rechazadas(self):
        with self.assertRaises(ValidationError): self.atender(huella_foto='foto-cambiada')
        self.alumno.estado='INACTIVO'
        with self.assertRaises(ValidationError): self.atender()
        self.loan_create.assert_not_called()

    def test_prestamo_duplicado_rechazado(self):
        self.loan_filter.return_value.exists.return_value=True
        with self.assertRaises(ValidationError): self.atender()
        self.loan_create.assert_not_called()

    def test_cancelacion_libera_ejemplar_y_registra_movimiento(self):
        reserva_service.cerrar_reserva(4,self.operador)
        self.assertEqual(self.reserva.estado,'CANCELADA')
        self.assertEqual(self.copia.estado,'DISPONIBLE')
        self.assertEqual(self.movimiento.call_args.kwargs['motivo'],'CANCELACION')

    def test_vencimiento_no_puede_anticiparse(self):
        with self.assertRaises(ValidationError): reserva_service.cerrar_reserva(4,self.operador,vencida=True)
        self.reserva.fecha_limite_recojo=timezone.now()-timedelta(hours=1)
        reserva_service.cerrar_reserva(4,self.operador,vencida=True)
        self.assertEqual(self.reserva.estado,'VENCIDA')
        self.assertEqual(self.movimiento.call_args.kwargs['motivo'],'VENCIMIENTO_RESERVA')

    def test_no_cancela_reserva_con_prestamo(self):
        self.loan_filter.return_value.exists.return_value=True
        with self.assertRaises(ValidationError): reserva_service.cerrar_reserva(4,self.operador)
        self.assertEqual(self.copia.estado,'RESERVADO')

    def test_devolucion_libera_y_cierra_prestamo(self):
        self.copia.estado='PRESTADO'
        devolucion_service.registrar_devolucion(5,'BUENO','',self.operador)
        self.assertEqual(self.prestamo.estado,'DEVUELTO')
        self.assertEqual(self.copia.estado,'DISPONIBLE')
        self.assertEqual(self.movimiento.call_args.kwargs['motivo'],'DEVOLUCION')

    def test_libro_danado_no_queda_disponible(self):
        self.copia.estado='PRESTADO'
        devolucion_service.registrar_devolucion(5,'DANADO','Tapa dañada',self.operador)
        self.assertEqual(self.copia.estado,'NO_DISPONIBLE')

    def test_devolucion_duplicada_o_condicion_falsa_rechazada(self):
        self.prestamo.estado='DEVUELTO'
        with self.assertRaises(ValidationError): devolucion_service.registrar_devolucion(5,'BUENO','',self.operador)
        with self.assertRaises(ValidationError): devolucion_service.registrar_devolucion(5,'INVENTADO','',self.operador)
        self.return_create.assert_not_called()

    def test_manual_no_contradice_prestamo(self):
        self.loan_filter.return_value.exclude.return_value.exists.return_value=True
        with self.assertRaises(ValidationError): inventario_service.editar_ejemplar(3,'Estante','DISPONIBLE',self.operador)

    def test_manual_no_contradice_reserva(self):
        self.reserve_filter.return_value.exists.return_value=True
        with self.assertRaises(ValidationError): inventario_service.editar_ejemplar(3,'Estante','DISPONIBLE',self.operador)

    def test_no_se_asigna_prestado_sin_operacion(self):
        with self.assertRaises(ValidationError): inventario_service.editar_ejemplar(3,'Estante','PRESTADO',self.operador)

    def test_ubicacion_actualiza_movimiento(self):
        self.copia.estado='DISPONIBLE'
        inventario_service.editar_ejemplar(3,'Estante 7','DISPONIBLE',self.operador)
        self.assertEqual(self.copia.ubicacion,'Estante 7')
        self.assertEqual(self.movimiento.call_args.kwargs['motivo'],'AJUSTE')

    def test_altas_generan_codigos_distintos(self):
        lock=self.enterContext(patch.object(Libro.objects,'select_for_update'))
        lock.return_value.get.return_value=self.libro
        crear=self.enterContext(patch.object(Ejemplar.objects,'create',side_effect=lambda **kw:Ejemplar(**kw)))
        inventario_service.agregar_ejemplares(2,3,'A1',self.operador)
        codigos=[c.kwargs['codigo_inventario'] for c in crear.call_args_list]
        self.assertEqual(len(set(codigos)),3)
        self.assertTrue(all(len(c)<=40 for c in codigos))

    def test_reserva_nueva_registra_stock_y_movimiento(self):
        self.copia.estado='DISPONIBLE'
        crear=self.enterContext(patch.object(Reserva.objects,'create',return_value=self.reserva))
        reserva_service.registrar_reserva(self.alumno,self.copia,timezone.now()+timedelta(hours=24),'',self.operador)
        self.assertEqual(self.copia.estado,'RESERVADO')
        self.assertEqual(self.movimiento.call_args.kwargs['motivo'],'RESERVA')
        crear.assert_called_once()

    def test_estudiante_no_puede_operar_servicios(self):
        with self.assertRaises(PermissionDenied): inventario_service.agregar_ejemplares(2,1,'',self.alumno)
        self.reserva.id_usuario_id = 999
        with self.assertRaises(PermissionDenied): reserva_service.cerrar_reserva(4,self.alumno)
        with self.assertRaises(PermissionDenied): self.atender(operador=self.alumno)
        with self.assertRaises(PermissionDenied): devolucion_service.registrar_devolucion(5,'BUENO','',self.alumno)

    def test_categoria_duplicada_no_se_guarda(self):
        filtro=self.enterContext(patch.object(Categoria.objects,'filter'))
        filtro.return_value.exclude.return_value.exists.return_value=True
        with self.assertRaises(ValidationError): categoria_service.guardar_categoria({'nombre':'Ciencia'},self.operador)


class PortadaTests(SimpleTestCase):
    def test_portada_se_convierte_a_jpeg_para_blob(self):
        _,png=cv2.imencode('.png',np.full((80,60,3),120,np.uint8))
        foto=preparar_portada(SimpleUploadedFile('portada.png',png.tobytes(),content_type='image/png'))
        self.assertTrue(foto.startswith(b'\xff\xd8'))
        self.assertEqual(cv2.imdecode(np.frombuffer(foto,np.uint8),cv2.IMREAD_COLOR).shape,(80,60,3))

    def test_archivo_y_tamano_invalidos(self):
        for datos in [b'<script>incorrecto</script>',b'x'*2_000_001]:
            with self.assertRaises(ValidationError): preparar_portada(SimpleUploadedFile('x.jpg',datos))


@override_settings(ALLOWED_HOSTS=['testserver','localhost'], SECURE_SSL_REDIRECT=False,
                   SESSION_ENGINE='django.contrib.sessions.backends.cache')
class PermisosPanelTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.alumno=Usuario(pk=10,rol='ESTUDIANTE',estado='ACTIVO',password='hash')
        self.operador=Usuario(pk=9,rol='BIBLIOTECARIO',estado='ACTIVO',password='!')
        self.get=self.enterContext(patch.object(Usuario.objects,'get',return_value=self.alumno))

    def test_todas_las_rutas_rechazan_estudiantes(self):
        client=Client(); client.force_login(self.alumno,backend='app.backends.UsuarioBackend')
        for pattern in get_resolver().url_patterns:
            if not str(pattern.pattern).startswith('bibliotecario/'): continue
            url=reverse(pattern.name,kwargs={'pk':1} if '<int:pk>' in str(pattern.pattern) else {})
            with self.subTest(ruta=url):
                self.assertIn(client.get(url).status_code,(403,405))
                self.assertIn(client.post(url,{}).status_code,(403,405))

    def test_acceso_anonimo_no_es_publico(self):
        for name in ['bib_inicio','bib_libros','bib_categorias','bib_ejemplares','bib_reservas','bib_prestamos','bib_devoluciones','bib_usuarios','bib_inventario','bib_reportes']:
            self.assertEqual(Client().get(reverse(name)).status_code,302)

    @override_settings(DEBUG=False)
    def test_acceso_desarrollo_inaccesible_en_produccion(self):
        self.assertEqual(Client().get('/desarrollo/bibliotecario/token/',HTTP_HOST='localhost',REMOTE_ADDR='127.0.0.1').status_code,404)
        with self.assertRaises(CommandError): call_command('sesion_bibliotecario',crear_operador=True,stdout=StringIO())

    @override_settings(DEBUG=True)
    def test_acceso_desarrollo_no_admite_cliente_remoto(self):
        self.assertEqual(Client().get('/desarrollo/bibliotecario/token/',HTTP_HOST='localhost',REMOTE_ADDR='192.0.2.4').status_code,404)

    @override_settings(DEBUG=True)
    def test_token_invalido_local_no_crea_sesion(self):
        self.assertEqual(Client().get('/desarrollo/bibliotecario/falso/',HTTP_HOST='localhost',REMOTE_ADDR='127.0.0.1').status_code,410)

    @override_settings(DEBUG=True)
    def test_acceso_local_exige_post_csrf_y_limita_sesion(self):
        client=Client(enforce_csrf_checks=True)
        self.get.return_value=self.operador
        with patch('app.views.bibliotecario_view.comprobar_acceso',return_value=self.operador) as validar:
            response=client.get('/desarrollo/bibliotecario/firma/',HTTP_HOST='localhost',REMOTE_ADDR='127.0.0.1')
            self.assertEqual(response.status_code,200)
            self.assertEqual(client.post('/desarrollo/bibliotecario/firma/',{},HTTP_HOST='localhost').status_code,403)
            response=client.post('/desarrollo/bibliotecario/firma/',{'csrfmiddlewaretoken':client.cookies['csrftoken'].value},HTTP_HOST='localhost',REMOTE_ADDR='127.0.0.1')
            self.assertEqual(response.status_code,302)
            validar.assert_called_with('firma',consumir=True)
        self.assertTrue(client.session['bibliotecario_desarrollo'])
        self.assertLessEqual(client.session.get_expiry_age(),3600)
        self.assertEqual(client.get('/bibliotecario/',HTTP_HOST='localhost',REMOTE_ADDR='192.0.2.3').status_code,403)

    @override_settings(DEBUG=True)
    def test_comando_no_crea_operador_sin_opcion_explicita(self):
        with patch.object(Usuario.objects,'get_or_create') as crear:
            with self.assertRaises(CommandError): call_command('sesion_bibliotecario',stdout=StringIO())
            crear.assert_not_called()

    @override_settings(DEBUG=True)
    def test_boton_local_abre_sesion_con_csrf_sin_datos_reales(self):
        client = Client(enforce_csrf_checks=True)
        self.get.return_value = self.operador
        with patch('app.views.bibliotecario_view.obtener_operador_desarrollo', return_value=(self.operador, False)) as obtener:
            home = client.get('/', HTTP_HOST='localhost', REMOTE_ADDR='127.0.0.1')
            self.assertContains(home, 'Panel del bibliotecario')
            obtener.assert_not_called()
            self.assertEqual(client.get(reverse('bib_abrir_desarrollo'), HTTP_HOST='localhost').status_code, 405)
            self.assertEqual(client.post(reverse('bib_abrir_desarrollo'), HTTP_HOST='localhost').status_code, 403)
            obtener.assert_not_called()
            response = client.post(reverse('bib_abrir_desarrollo'),
                {'csrfmiddlewaretoken': client.cookies['csrftoken'].value},
                HTTP_HOST='localhost', REMOTE_ADDR='127.0.0.1')
            self.assertRedirects(response, reverse('bib_inicio'), fetch_redirect_response=False)
            obtener.assert_called_once()
        self.assertTrue(client.session['bibliotecario_desarrollo'])
        self.assertLessEqual(client.session.get_expiry_age(), 3600)

    @override_settings(DEBUG=False)
    def test_boton_oculto_y_acceso_bloqueado_en_produccion(self):
        client = Client()
        self.assertNotContains(client.get('/', HTTP_HOST='localhost'), 'Panel del bibliotecario')
        with patch('app.views.bibliotecario_view.obtener_operador_desarrollo') as obtener:
            self.assertEqual(client.post(reverse('bib_abrir_desarrollo'), HTTP_HOST='localhost').status_code, 404)
            obtener.assert_not_called()

    @override_settings(DEBUG=True)
    def test_boton_no_admite_cliente_remoto_ni_proxy(self):
        for meta in [{'REMOTE_ADDR': '192.0.2.3'}, {'REMOTE_ADDR': '127.0.0.1', 'HTTP_X_FORWARDED_FOR': '192.0.2.3'}]:
            with self.subTest(meta=meta), patch('app.views.bibliotecario_view.obtener_operador_desarrollo') as obtener:
                client = Client()
                self.assertNotContains(client.get('/', HTTP_HOST='localhost', **meta), 'Panel del bibliotecario')
                self.assertEqual(client.post(reverse('bib_abrir_desarrollo'), HTTP_HOST='localhost', **meta).status_code, 404)
                obtener.assert_not_called()
