from django.urls import path
from app.views import bibliotecario_view as biblioteca
from app.views import categoria_view as categorias
from app.views import libro_view as libros
from app.views import ejemplar_view as ejemplares
from app.views import reserva_view as reservas
from app.views import recomendacion_view as recomendaciones
from app.views import prestamo_view as prestamos
from app.views import devolucion_view as devoluciones
from app.views import usuario_bibliotecario_view as usuarios
from app.views import inventario_view as inventario
from app.views import reporte_view as reportes

urlpatterns = [
    path("desarrollo/abrir-bibliotecario/", biblioteca.abrir_panel_desarrollo, name="bib_abrir_desarrollo"),
    path("desarrollo/bibliotecario/<str:token>/", biblioteca.acceso_desarrollo, name="bib_acceso_desarrollo"),
    path("bibliotecario/", biblioteca.panel, name="bib_inicio"),
    path("bibliotecario/categorias/", categorias.categorias, name="bib_categorias"),
    path("bibliotecario/categorias/nueva/", categorias.categoria_form, name="bib_categoria_nueva"),
    path("bibliotecario/categorias/<int:pk>/editar/", categorias.categoria_form, name="bib_categoria_editar"),
    path("bibliotecario/categorias/<int:pk>/estado/", categorias.categoria_estado, name="bib_categoria_estado"),
    path("bibliotecario/libros/", libros.libros, name="bib_libros"),
    path("bibliotecario/libros/nuevo/", libros.libro_form, name="bib_libro_nuevo"),
    path("bibliotecario/libros/<int:pk>/", libros.libro_detalle, name="bib_libro_detalle"),
    path("bibliotecario/libros/<int:pk>/editar/", libros.libro_form, name="bib_libro_editar"),
    path("bibliotecario/libros/<int:pk>/estado/", libros.libro_estado, name="bib_libro_estado"),
    path("bibliotecario/libros/<int:pk>/portada/", libros.portada, name="bib_portada"),
    path("bibliotecario/ejemplares/", ejemplares.ejemplares, name="bib_ejemplares"),
    path("bibliotecario/ejemplares/nuevo/", ejemplares.ejemplar_form, name="bib_ejemplar_nuevo"),
    path("bibliotecario/ejemplares/<int:pk>/editar/", ejemplares.ejemplar_form, name="bib_ejemplar_editar"),
    path("bibliotecario/reservas/", reservas.reservas, name="bib_reservas"),
    path("bibliotecario/reservas/nueva/", reservas.nueva_reserva, name="bib_reserva_nueva"),
    path("bibliotecario/reservas/<int:pk>/cancelar/", reservas.cancelar_reserva, name="bib_reserva_cancelar"),
    path("bibliotecario/reservas/<int:pk>/atender/", prestamos.recojo, name="bib_recojo"),
    path("bibliotecario/reservas/<int:pk>/confirmar/", prestamos.confirmar_recojo, name="bib_recojo_confirmar"),
    path("bibliotecario/prestamos/", prestamos.prestamos, name="bib_prestamos"),
    path("bibliotecario/prestamos/<int:pk>/devolver/", devoluciones.devolver, name="bib_devolver"),
    path("bibliotecario/devoluciones/", devoluciones.devoluciones, name="bib_devoluciones"),
    path("bibliotecario/usuarios/", usuarios.usuarios, name="bib_usuarios"),
    path("bibliotecario/usuarios/<int:pk>/", usuarios.detalle_usuario, name="bib_usuario_detalle"),
    path("bibliotecario/usuarios/<int:pk>/estado/", usuarios.usuario_estado, name="bib_usuario_estado"),
    path("bibliotecario/inventario/", inventario.inventario, name="bib_inventario"),
    path("bibliotecario/reportes/", reportes.reportes, name="bib_reportes"),
        # RECOMENDACIONES DE LIBROS
    path(
        "bibliotecario/recomendaciones/",
        recomendaciones.recomendaciones_panel,
        name="bib_recomendaciones"
    ),
    path(
        "bibliotecario/recomendaciones/agregar/",
        recomendaciones.agregar,
        name="bib_recomendacion_agregar"
    ),
    path(
        "bibliotecario/recomendaciones/<int:pk>/estado/",
        recomendaciones.cambiar_estado,
        name="bib_recomendacion_estado"
    ),
    path(
        "bibliotecario/recomendaciones/<int:pk>/retirar/",
        recomendaciones.retirar,
        name="bib_recomendacion_retirar"
    ),
    path(
        "bibliotecario/recomendaciones/<int:pk>/mover/",
        recomendaciones.mover,
        name="bib_recomendacion_mover"
    ),
]
