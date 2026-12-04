from django import forms
from app.forms.panel_form import EstiloPanel
from app.models import Ejemplar, Libro


class AltaEjemplaresForm(EstiloPanel, forms.Form):
    libro = forms.ModelChoiceField(queryset=Libro.objects.none(), label='Libro')
    cantidad = forms.IntegerField(min_value=1, max_value=100, initial=1, label='Cantidad')
    ubicacion = forms.CharField(max_length=100, required=False, label='Ubicación')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['libro'].queryset = Libro.objects.filter(estado=True).defer('imagen_portada').order_by('titulo')


class EjemplarForm(EstiloPanel, forms.ModelForm):
    class Meta:
        model = Ejemplar
        fields = ['ubicacion', 'estado']
        labels = {'ubicacion': 'Ubicación', 'estado': 'Estado'}
