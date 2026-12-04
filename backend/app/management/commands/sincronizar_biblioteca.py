from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from app.models import Prestamo, Reserva, Usuario
from app.services.reserva_service import cerrar_reserva


class Command(BaseCommand):
    help = 'Libera reservas vencidas con movimientos y actualiza el estado de préstamos vencidos.'

    def add_arguments(self, parser):
        parser.add_argument('--operador', required=True, type=int)

    def handle(self, *args, **options):
        try:
            operador = Usuario.objects.get(pk=options['operador'], rol='BIBLIOTECARIO', estado='ACTIVO')
        except Usuario.DoesNotExist as exc:
            raise CommandError('Indica un bibliotecario activo.') from exc
        count = 0
        for pk in Reserva.objects.filter(estado='PENDIENTE', fecha_limite_recojo__lte=timezone.now()).values_list('pk', flat=True).iterator():
            try:
                cerrar_reserva(pk, operador, vencida=True)
                count += 1
            except ValidationError:
                # Otra operación pudo atender o cerrar la reserva en paralelo.
                continue
        vencidos = Prestamo.objects.filter(estado='ACTIVO', fecha_vencimiento__lte=timezone.now()).update(estado='VENCIDO')
        self.stdout.write(f'Reservas liberadas: {count}. Préstamos marcados vencidos: {vencidos}.')
