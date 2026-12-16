from django import forms
from django.utils import timezone
from app.forms.reporte_form import ReporteForm


class HistorialForm(ReporteForm):
    tipo = forms.ChoiceField(required=False, label='Actividad', choices=[
        ('', 'Toda la actividad'), ('reserva', 'Reservas'), ('prestamo', 'Préstamos'), ('devolucion', 'Devoluciones')])
    estado = forms.ChoiceField(required=False, label='Estado', choices=[
        ('', 'Todos los estados'), ('RESERVADO', 'Reservado'),
        ('PRESTADO', 'Prestado'), ('DEVUELTO', 'Devuelto'),
        ('CANCELADO', 'Cancelado'), ('VENCIDO', 'Vencido'),
    ])

    def clean(self):
        datos = super().clean()
        for campo in ('desde', 'hasta'):
            if datos.get(campo) and datos[campo] > timezone.localdate():
                self.add_error(campo, 'Selecciona una fecha hasta hoy.')
        return datos

