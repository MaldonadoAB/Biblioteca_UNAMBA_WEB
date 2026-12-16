from datetime import timedelta
from zoneinfo import ZoneInfo
from django import forms
from django.utils import timezone
from app.forms.panel_form import EstiloPanel
from app.forms.prestamo_form import FechaLocalField
from app.models import Ejemplar, Usuario


class ReservaEstudianteForm(forms.Form):
    fecha_recojo = forms.DateField(
        label='Fecha de recojo',
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            format='%Y-%m-%d', attrs={'type': 'date', 'class': 'studentFormControl'},
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        hoy = timezone.localdate(timezone=ZoneInfo('America/Lima'))
        self.fields['fecha_recojo'].widget.attrs['min'] = hoy.isoformat()
        self.initial.setdefault('fecha_recojo', hoy + timedelta(days=1))

    def clean_fecha_recojo(self):
        fecha = self.cleaned_data['fecha_recojo']
        if fecha < timezone.localdate(timezone=ZoneInfo('America/Lima')):
            raise forms.ValidationError('La fecha de recojo no puede ser anterior a hoy.')
        return fecha


class ReservaForm(EstiloPanel, forms.Form):
    estudiante = forms.ModelChoiceField(queryset=Usuario.objects.none(), label='Estudiante')
    ejemplar = forms.ModelChoiceField(queryset=Ejemplar.objects.none(), label='Ejemplar disponible')
    fecha_limite_recojo = FechaLocalField(label='Límite de recojo',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'))
    observacion = forms.CharField(max_length=255, required=False, label='Observación')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['estudiante'].queryset = Usuario.objects.filter(rol='ESTUDIANTE', estado='ACTIVO').defer('password','foto_registro').order_by('apellidos')
        self.fields['ejemplar'].queryset = Ejemplar.objects.filter(estado='DISPONIBLE', id_libro__estado=True).select_related('id_libro').defer('id_libro__imagen_portada')
        self.initial['fecha_limite_recojo'] = timezone.localtime(timezone.now()+timedelta(hours=24), ZoneInfo('America/Lima')).strftime('%Y-%m-%dT%H:%M')

    def clean_fecha_limite_recojo(self):
        fecha = self.cleaned_data['fecha_limite_recojo']
        if fecha <= timezone.now():
            raise forms.ValidationError('El plazo de recojo debe estar en el futuro.')
        return fecha
