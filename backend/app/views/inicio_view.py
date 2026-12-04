from django.shortcuts import render
from django.views.decorators.cache import never_cache
from app.services.desarrollo_service import es_local

@never_cache
def inicio(request):
    return render(request, "inicio.html", {'mostrar_panel_bibliotecario': es_local(request)})
