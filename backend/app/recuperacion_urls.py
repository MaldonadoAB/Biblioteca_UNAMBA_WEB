from django.urls import path

from app.views.recuperacion import (
    SolicitarRecuperacion, RecuperacionEnviada,
    ConfirmarRecuperacion, RecuperacionCompleta,
)

urlpatterns = [
    path('', SolicitarRecuperacion.as_view(), name='password_reset'),
    path('enviado/', RecuperacionEnviada.as_view(), name='password_reset_done'),
    path('confirmar/<uidb64>/<token>/', ConfirmarRecuperacion.as_view(), name='password_reset_confirm'),
    path('completo/', RecuperacionCompleta.as_view(), name='password_reset_complete'),
]
