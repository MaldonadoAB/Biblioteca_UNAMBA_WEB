from django import forms
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import password_validators_help_texts
from django.core.validators import MaxLengthValidator
from django.utils.translation import override

from app.models import EscuelaProfesional


class CambioPasswordForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            campo.max_length = 1024
            campo.validators.append(MaxLengthValidator(1024, message='La contraseña es demasiado larga.'))
            campo.widget.attrs.update({'class': 'studentInput', 'maxlength': 1024})
            campo.error_messages.update(required='Completa este campo.', max_length='La contraseña es demasiado larga.')
            campo.label = {
                'old_password': 'Contraseña actual',
                'new_password1': 'Nueva contraseña',
                'new_password2': 'Confirmar nueva contraseña',
            }[nombre]

    def clean_new_password1(self):
        nueva = self.cleaned_data['new_password1']
        if self.user.check_password(nueva):
            raise forms.ValidationError('Elige una contraseña diferente a la actual.')
        return nueva


class LoginForm(forms.Form):
    email = forms.EmailField(max_length=150, label='Correo institucional')
    password = forms.CharField(strip=False, max_length=1024, widget=forms.PasswordInput)
    remember = forms.BooleanField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].error_messages.update(
            required='Ingresa tu correo.', invalid='Ingresa un correo válido.',
            max_length='El correo es demasiado largo.',
        )
        self.fields['password'].error_messages.update(
            required='Ingresa tu contraseña.', max_length='La contraseña es demasiado larga.',
        )


class RegistroForm(forms.Form):
    codigo_estudiante = forms.RegexField(
        regex=r'^[0-9]{6}$', min_length=6, max_length=6,
        label='Código de estudiante',
        error_messages={'invalid': 'Ingresa exactamente seis dígitos.'},
    )
    nombres = forms.CharField(max_length=100, label='Nombres')
    apellidos = forms.CharField(max_length=100, label='Apellidos')
    correo = forms.EmailField(max_length=150, label='Correo institucional')
    escuela = forms.ModelChoiceField(
        queryset=EscuelaProfesional.objects.none(), label='Escuela profesional',
        empty_label='Selecciona tu escuela profesional',
    )
    password = forms.CharField(
        strip=False, max_length=1024, widget=forms.PasswordInput,
        label='Contraseña',
    )
    password_confirmacion = forms.CharField(
        strip=False, max_length=1024, widget=forms.PasswordInput,
        label='Confirmar contraseña',
    )
    foto_registro = forms.CharField(
        widget=forms.HiddenInput, max_length=800_023,
        error_messages={'required': 'Completa la captura facial antes de crear tu cuenta.'},
    )
    captura_token = forms.CharField(
        widget=forms.HiddenInput, max_length=1024,
        error_messages={'required': 'Completa la captura de 2 segundos.'},
    )
    consentimiento_facial = forms.BooleanField(
        label='Consentimiento para la fotografía facial',
        error_messages={'required': 'Debes aceptar el tratamiento de tu fotografía facial.'},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['escuela'].queryset = EscuelaProfesional.objects.filter(
            estado=True
        ).order_by('nombre')
        for name, field in self.fields.items():
            field.error_messages.update(
                required=field.error_messages.get('required', 'Completa este campo.'),
                max_length='Este valor es demasiado largo.',
                min_length='Ingresa exactamente 6 dígitos.',
            )
            if name not in ('foto_registro', 'captura_token', 'consentimiento_facial'):
                field.error_messages['required'] = 'Completa este campo.'
            field.widget.attrs['class'] = 'formControl'
            field.widget.attrs['autocomplete'] = {
                'nombres': 'given-name', 'apellidos': 'family-name',
                'correo': 'email', 'password': 'new-password',
                'password_confirmacion': 'new-password',
            }.get(name, 'off')
        self.fields['codigo_estudiante'].widget.attrs['inputmode'] = 'numeric'
        self.fields['codigo_estudiante'].widget.attrs['pattern'] = '[0-9]{6}'
        self.fields['correo'].widget.attrs['placeholder'] = '123456@unamba.edu.pe'
        self.fields['correo'].error_messages['invalid'] = 'Ingresa un correo válido.'
        self.fields['escuela'].error_messages['invalid_choice'] = 'Selecciona una escuela válida.'
        with override('es'):
            self.password_help = password_validators_help_texts()
        self.fields['consentimiento_facial'].widget.attrs.pop('class', None)

    @property
    def campos_estudiante(self):
        return [self[name] for name in (
            'codigo_estudiante', 'correo', 'nombres', 'apellidos', 'escuela',
            'password', 'password_confirmacion',
        )]

class ActualizarFotoForm(forms.Form):
    password = forms.CharField(
        strip=False,
        max_length=1024,
        widget=forms.PasswordInput(
            attrs={
                'class': 'studentInput',
                'autocomplete': 'current-password',
            }
        ),
        label='Contraseña actual',
        error_messages={
            'required': 'Ingresa tu contraseña actual.'
        },
    )

    foto_registro = forms.CharField(
        widget=forms.HiddenInput,
        max_length=800_023,
        error_messages={
            'required': 'Completa la captura facial.'
        },
    )

    captura_token = forms.CharField(
        widget=forms.HiddenInput,
        max_length=1024,
        error_messages={
            'required': 'Completa la captura automática.'
        },
    )



class RegistroBibliotecarioForm(forms.Form):
    nombres = forms.CharField(max_length=100, label='Nombres')
    apellidos = forms.CharField(max_length=100, label='Apellidos')
    correo = forms.EmailField(max_length=150, label='Correo electrónico')
    password = forms.CharField(
        strip=False, max_length=1024, label='Contraseña inicial',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    password_confirmacion = forms.CharField(
        strip=False, max_length=1024, label='Confirmar contraseña',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs['class'] = 'control'

    def clean(self):
        datos = super().clean()
        if ('password' in datos and 'password_confirmacion' in datos
                and datos['password'] != datos['password_confirmacion']):
            self.add_error('password_confirmacion', 'Las contraseñas deben coincidir.')
        return datos
