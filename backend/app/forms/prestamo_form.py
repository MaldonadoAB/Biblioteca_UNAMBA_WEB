from datetime import timedelta
from zoneinfo import ZoneInfo
from django import forms
from django.utils import timezone
from app.forms.panel_form import EstiloPanel


class FechaLocalField(forms.DateTimeField):
    def to_python(self, value):
        with timezone.override('America/Lima'):
            return super().to_python(value)


class PrestamoForm(EstiloPanel, forms.Form):
    fecha_vencimiento = FechaLocalField(label='Fecha y hora de vencimiento',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M'])
    observacion = forms.CharField(max_length=255, required=False, label='Observación')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial['fecha_vencimiento'] = timezone.localtime(
            timezone.now() + timedelta(days=7), ZoneInfo('America/Lima')).strftime('%Y-%m-%dT%H:%M')

    def clean_fecha_vencimiento(self):
        valor = self.cleaned_data['fecha_vencimiento']
        if valor <= timezone.now():
            raise forms.ValidationError('El vencimiento debe ser posterior al momento actual.')
        return valor
