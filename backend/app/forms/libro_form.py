from datetime import date
from django import forms
from app.forms.panel_form import EstiloPanel
from app.models import Categoria, EscuelaProfesional, Libro
from app.services.libros import preparar_portada


class LibroForm(EstiloPanel, forms.ModelForm):
    portada = forms.FileField(
        required=False,
        label='Portada (JPG, PNG o WEBP)',
        widget=forms.FileInput(attrs={
            'accept': 'image/jpeg,image/png,image/webp'
        })
    )

    quitar_portada = forms.BooleanField(
        required=False,
        label='Quitar portada actual'
    )

    escuelas = forms.ModelMultipleChoiceField(
        queryset=EscuelaProfesional.objects.none(),
        required=False,
        label='Escuelas profesionales',
        widget=forms.CheckboxSelectMultiple()
    )

    cantidad_ejemplares = forms.IntegerField(
        min_value=0,
        max_value=100,
        initial=1,
        label='Ejemplares iniciales',
        required=False
    )

    ubicacion = forms.CharField(
        max_length=100,
        required=False,
        label='Ubicación inicial'
    )

    class Meta:
        model = Libro
        fields = [
            'titulo',
            'autor',
            'isbn',
            'id_categoria',
            'editorial',
            'anio_publicacion',
            'descripcion'
        ]

        labels = {
            'titulo': 'Título',
            'autor': 'Autor',
            'isbn': 'ISBN',
            'id_categoria': 'Categoría',
            'editorial': 'Editorial',
            'anio_publicacion': 'Año de publicación',
            'descripcion': 'Descripción'
        }

        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 4})
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        from django.db.models import Q

        self.fields['id_categoria'].queryset = Categoria.objects.filter(
            Q(estado=True) |
            Q(pk=self.instance.id_categoria_id)
        ).order_by('nombre')

        actuales = (
            list(
                self.instance.libroescuelaprofesional_set.values_list(
                    'id_escuela_id',
                    flat=True
                )
            ) if self.instance.pk else []
        )

        self.fields['escuelas'].queryset = EscuelaProfesional.objects.filter(
            Q(estado=True) |
            Q(pk__in=actuales)
        ).order_by('nombre')

        if self.instance.pk:
            self.initial['escuelas'] = actuales
            del self.fields['cantidad_ejemplares']
            del self.fields['ubicacion']

    def clean_isbn(self):
        return self.cleaned_data.get('isbn') or None

    def clean_anio_publicacion(self):
        anio = self.cleaned_data.get('anio_publicacion')

        if anio is not None and not 1 <= anio <= date.today().year + 1:
            raise forms.ValidationError(
                'Ingresa un año de publicación válido.'
            )

        return anio

    def clean_portada(self):
        archivo = self.cleaned_data.get('portada')

        return preparar_portada(archivo) if archivo else None
