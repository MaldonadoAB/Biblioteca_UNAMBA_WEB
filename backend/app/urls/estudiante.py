from django.urls import path
from app.views.estudiante_view import mi_cuenta
from app.views.facial_view import probar_reserva
from app.views import libro_view as libros
from app.views import reserva_view as reservas
from app.views import estudiante_view as estudiantes

urlpatterns = [
    path("mi-cuenta/", mi_cuenta, name="mi_cuenta"),
    path("mi-cuenta/probar-reserva/", probar_reserva, name="probar_reserva"),
    path("mi-cuenta/catalogo/", libros.catalogo, name="est_catalogo"),
    path("mi-cuenta/libros/<int:pk>/", libros.detalle_estudiante, name="est_libro"),
    path("mi-cuenta/libros/<int:pk>/portada/", libros.portada_estudiante, name="est_portada"),
    path("mi-cuenta/libros/<int:pk>/reservar/", reservas.preparar_reserva, name="est_reservar"),
    path("mi-cuenta/libros/<int:pk>/verificar/", reservas.verificar_reserva, name="est_verificar_reserva"),
    path("mi-cuenta/libros/<int:pk>/confirmar/", reservas.confirmar_reserva, name="est_confirmar_reserva"),
    path("mi-cuenta/reservas/", estudiantes.reservas, name="est_reservas"),
    path("mi-cuenta/reservas/<int:pk>/", estudiantes.detalle_reserva, name="est_reserva_detalle"),
    path("mi-cuenta/reservas/<int:pk>/cancelar/", reservas.cancelar_mi_reserva, name="est_cancelar_reserva"),
    path("mi-cuenta/actualizar-vencimientos/", reservas.actualizar_mis_vencimientos, name="est_actualizar"),
    path("mi-cuenta/prestamos/", estudiantes.prestamos, name="est_prestamos"),
    path("mi-cuenta/historial/", estudiantes.historial, name="est_historial"),
    path("mi-cuenta/perfil/", estudiantes.perfil, name="est_perfil"),
    path("mi-cuenta/perfil/actualizar-foto/", estudiantes.actualizar_foto, name="est_actualizar_foto"),
]