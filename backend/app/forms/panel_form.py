from django import forms


class EstiloPanel:
    """Presentación y errores comunes de los formularios administrativos."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.error_messages.update(required='Completa este campo.', invalid='Revisa este valor.',
                                        invalid_choice='Selecciona una opción válida.')
            campo.widget.attrs['class'] = 'check' if isinstance(campo.widget, forms.CheckboxInput) else 'control'


class EstadoUsuarioForm(EstiloPanel, forms.Form):
    estado = forms.ChoiceField(choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')])
