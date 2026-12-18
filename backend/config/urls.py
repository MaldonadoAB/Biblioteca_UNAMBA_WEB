"""Rutas del monolito Django, organizadas por área funcional."""

from django.contrib import admin
from django.urls import path, include

from app.views import bibliotecario, estudiante, inicio, reconocimiento_facial, usuario

urlpatterns = [
    path("admin/", admin.site.urls),

    # Inicio y catálogo público.
    path('', inicio.inicio, name='inicio'),
    path('catalogo/', inicio.catalogo_publico, name='catalogo_publico'),
    path('catalogo/<int:pk>/', inicio.detalle_libro_publico, name='detalle_libro_publico'),
    path('catalogo/<int:pk>/portada/', inicio.portada_publica, name='portada_publica'),

    # Acceso, registro y captura facial.
    path('login/', usuario.login_view, name='login'),
    path('registro/', usuario.registro_view, name='registro'),
    path('registro/validar-rostro/', reconocimiento_facial.validar_fotograma, name='validar_rostro'),
    path('logout/', usuario.logout_view, name='logout'),

    # Recuperación de contraseña.
    path('recuperar/', include('app.recuperacion_urls')),

    # Cuenta y servicios del estudiante.
    path('mi-cuenta/', estudiante.mi_cuenta, name='mi_cuenta'),
    path('mi-cuenta/catalogo/', estudiante.catalogo, name='est_catalogo'),
    path('mi-cuenta/libros/<int:pk>/', estudiante.detalle_estudiante, name='est_libro'),
    path('mi-cuenta/libros/<int:pk>/portada/', estudiante.portada_estudiante, name='est_portada'),
    path('mi-cuenta/libros/<int:pk>/reservar/', estudiante.preparar_reserva, name='est_reservar'),
    path('mi-cuenta/libros/<int:pk>/verificar/', estudiante.verificar_reserva, name='est_verificar_reserva'),
    path('mi-cuenta/libros/<int:pk>/confirmar/', estudiante.confirmar_reserva, name='est_confirmar_reserva'),
    path('mi-cuenta/reservas/', estudiante.reservas, name='est_reservas'),
    path('mi-cuenta/reservas/<int:pk>/', estudiante.detalle_reserva, name='est_reserva_detalle'),
    path('mi-cuenta/reservas/<int:pk>/cancelar/', estudiante.cancelar_mi_reserva, name='est_cancelar_reserva'),
    path('mi-cuenta/actualizar-vencimientos/', estudiante.actualizar_mis_vencimientos, name='est_actualizar'),
    path('mi-cuenta/prestamos/', estudiante.prestamos, name='est_prestamos'),
    path('mi-cuenta/historial/', estudiante.historial, name='est_historial'),
    path('mi-cuenta/perfil/', estudiante.perfil, name='est_perfil'),
    path('mi-cuenta/perfil/actualizar-foto/', estudiante.actualizar_foto, name='est_actualizar_foto'),

    # Acceso local de desarrollo.
    path('desarrollo/abrir-bibliotecario/', usuario.abrir_panel_desarrollo, name='bib_abrir_desarrollo'),
    path('desarrollo/bibliotecario/<str:token>/', usuario.acceso_desarrollo, name='bib_acceso_desarrollo'),

    # Panel del bibliotecario: libros, inventario y operaciones.
    path('bibliotecario/', bibliotecario.panel, name='bib_inicio'),
    path('bibliotecario/categorias/', bibliotecario.categorias, name='bib_categorias'),
    path('bibliotecario/categorias/nueva/', bibliotecario.categoria_form, name='bib_categoria_nueva'),
    path('bibliotecario/categorias/<int:pk>/editar/', bibliotecario.categoria_form, name='bib_categoria_editar'),
    path('bibliotecario/categorias/<int:pk>/estado/', bibliotecario.categoria_estado, name='bib_categoria_estado'),
    path('bibliotecario/libros/', bibliotecario.libros, name='bib_libros'),
    path('bibliotecario/libros/nuevo/', bibliotecario.libro_form, name='bib_libro_nuevo'),
    path('bibliotecario/libros/<int:pk>/', bibliotecario.libro_detalle, name='bib_libro_detalle'),
    path('bibliotecario/libros/<int:pk>/editar/', bibliotecario.libro_form, name='bib_libro_editar'),
    path('bibliotecario/libros/<int:pk>/estado/', bibliotecario.libro_estado, name='bib_libro_estado'),
    path('bibliotecario/libros/<int:pk>/portada/', bibliotecario.portada, name='bib_portada'),
    path('bibliotecario/ejemplares/', bibliotecario.ejemplares, name='bib_ejemplares'),
    path('bibliotecario/ejemplares/nuevo/', bibliotecario.ejemplar_form, name='bib_ejemplar_nuevo'),
    path('bibliotecario/ejemplares/<int:pk>/editar/', bibliotecario.ejemplar_form, name='bib_ejemplar_editar'),
    path('bibliotecario/reservas/', bibliotecario.reservas, name='bib_reservas'),
    path('bibliotecario/reservas/nueva/', bibliotecario.nueva_reserva, name='bib_reserva_nueva'),
    path('bibliotecario/reservas/<int:pk>/cancelar/', bibliotecario.cancelar_reserva, name='bib_reserva_cancelar'),
    path('bibliotecario/reservas/<int:pk>/atender/', bibliotecario.recojo, name='bib_recojo'),
    path('bibliotecario/reservas/<int:pk>/verificar-recojo/', bibliotecario.verificar_recojo, name='bib_recojo_verificar'),
    path('bibliotecario/reservas/<int:pk>/confirmar/', bibliotecario.confirmar_recojo, name='bib_recojo_confirmar'),
    path('bibliotecario/prestamos/', bibliotecario.prestamos, name='bib_prestamos'),
    path('bibliotecario/prestamos/<int:pk>/devolver/', bibliotecario.devolver, name='bib_devolver'),
    path('bibliotecario/devoluciones/', bibliotecario.devoluciones, name='bib_devoluciones'),

    # Registro exclusivo de bibliotecarios.
    path('bibliotecario/registrar-bibliotecario/', bibliotecario.registrar_bibliotecario, name='bib_registrar_bibliotecario'),

    # Gestión de usuarios, inventario y reportes.
    path('bibliotecario/usuarios/', bibliotecario.usuarios, name='bib_usuarios'),
    path('bibliotecario/usuarios/<int:pk>/', bibliotecario.detalle_usuario, name='bib_usuario_detalle'),
    path('bibliotecario/usuarios/<int:pk>/estado/', bibliotecario.usuario_estado, name='bib_usuario_estado'),
    path('bibliotecario/inventario/', bibliotecario.inventario, name='bib_inventario'),
    path('bibliotecario/reportes/', bibliotecario.reportes, name='bib_reportes'),

    # Recomendaciones.
    path('bibliotecario/recomendaciones/', bibliotecario.recomendaciones_panel, name='bib_recomendaciones'),
    path('bibliotecario/recomendaciones/agregar/', bibliotecario.agregar_recomendacion, name='bib_recomendacion_agregar'),
    path('bibliotecario/recomendaciones/<int:pk>/estado/', bibliotecario.cambiar_estado_recomendacion, name='bib_recomendacion_estado'),
    path('bibliotecario/recomendaciones/<int:pk>/retirar/', bibliotecario.retirar_recomendacion, name='bib_recomendacion_retirar'),
    path('bibliotecario/recomendaciones/<int:pk>/mover/', bibliotecario.mover_recomendacion, name='bib_recomendacion_mover'),
]