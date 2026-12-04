from django import forms
from app.forms.panel_form import EstiloPanel
from app.models import Devolucion


class DevolucionForm(EstiloPanel, forms.Form):
    condicion_libro = forms.ChoiceField(choices=Devolucion.CONDICIONES, label='Condición del libro')
    observacion = forms.CharField(max_length=255, required=False, label='Observación',
                                  widget=forms.Textarea(attrs={'rows': 3}))
