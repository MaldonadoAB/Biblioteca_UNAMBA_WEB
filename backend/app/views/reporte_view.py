import csv
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET
from app.forms.reporte_form import ReporteForm
from app.services.panel_service import reportes as datos_reportes
from app.views.panel_comun import bibliotecario_required


@require_GET
@bibliotecario_required
def reportes(request):
    form = ReporteForm(request.GET)
    datos = datos_reportes(**form.cleaned_data) if form.is_valid() else None
    if datos is not None and request.GET.get('exportar') == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="reporte-biblioteca.csv"'
        response.write('\ufeff')
        writer = csv.writer(response)
        writer.writerow(['Sección', 'Indicador', 'Cantidad'])
        for clave, titulo in [('total_reservas', 'Reservas'), ('total_prestamos', 'Préstamos'), ('total_devoluciones', 'Devoluciones'), ('total_vencidos', 'Vencidos')]:
            writer.writerow(['Resumen', titulo, datos[clave]])
        for fila in datos['solicitados']:
            titulo = fila['id_ejemplar__id_libro__titulo']
            writer.writerow(['Libros solicitados', "'"+titulo if titulo.startswith(('=', '+', '-', '@')) else titulo, fila['total']])
        for fila in datos['disponibilidad']:
            writer.writerow(['Disponibilidad actual', fila['estado'], fila['total']])
        for fila in datos['periodos']:
            writer.writerow(['Préstamos mensuales', fila['mes'].strftime('%Y-%m'), fila['total']])
        for fila in datos['reservas_estado']:
            writer.writerow(['Reservas por estado', fila['estado_actual'], fila['total']])
        for fila in datos['condiciones']:
            writer.writerow(['Devoluciones por condición', fila['condicion_libro'], fila['total']])
        return response
    return render(request, 'bibliotecario/reportes.html', {'modulo': 'reportes', 'titulo': 'Reportes', 'form': form, 'reporte': datos})
