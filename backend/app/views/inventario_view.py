from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_GET
from app.models import Ejemplar, MovimientoInventario
from app.services import panel_service
from app.views.panel_comun import bibliotecario_required, paginar


@require_GET
@bibliotecario_required
def inventario(request):
    movimientos = MovimientoInventario.objects.select_related('id_ejemplar__id_libro', 'id_usuario_operador').defer(
        'id_ejemplar__id_libro__imagen_portada', 'id_usuario_operador__password', 'id_usuario_operador__foto_registro')
    if request.GET.get('q'):
        movimientos = movimientos.filter(Q(id_ejemplar__codigo_inventario__icontains=request.GET['q']) | Q(id_ejemplar__id_libro__titulo__icontains=request.GET['q']))
    return render(request, 'bibliotecario/inventario.html', {'modulo': 'inventario', 'titulo': 'Inventario', 'estados': Ejemplar.ESTADOS,
        'movimientos': movimientos.order_by('-fecha_movimiento', '-pk')[:100], **paginar(request, panel_service.ejemplares(request.GET))})
