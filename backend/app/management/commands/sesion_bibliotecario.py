from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand, CommandError
from app.models import Usuario
from app.services.desarrollo_service import emitir_acceso, obtener_operador_desarrollo


class Command(BaseCommand):
    help = 'Genera un enlace local, de un solo uso, para una sesión de bibliotecario de una hora.'

    def add_arguments(self, parser):
        parser.add_argument('--operador', type=int, help='ID de un bibliotecario activo existente.')
        parser.add_argument('--crear-operador', action='store_true', help='Crea o reutiliza un operador técnico sin contraseña.')
        parser.add_argument('--puerto', type=int, default=8000)

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Este comando solo funciona con DEBUG=True.')
        if not 1 <= options['puerto'] <= 65535:
            raise CommandError('Puerto inválido.')
        if options['crear_operador'] and options['operador']:
            raise CommandError('Elige --operador o --crear-operador.')
        if options['crear_operador']:
            try:
                operador, creado = obtener_operador_desarrollo()
            except PermissionDenied as exc:
                raise CommandError(str(exc)) from exc
            if creado:
                self.stdout.write('Se creó un operador técnico sin contraseña en usuario; no es un registro definitivo.')
        elif options['operador']:
            try:
                operador = Usuario.objects.get(pk=options['operador'])
            except Usuario.DoesNotExist as exc:
                raise CommandError('No existe ese operador.') from exc
        else:
            raise CommandError('Indica --operador ID o --crear-operador. No se crearán cuentas sin esa opción.')
        if operador.rol != 'BIBLIOTECARIO' or not operador.is_active:
            raise CommandError('El operador debe ser bibliotecario y estar activo.')
        token = emitir_acceso(operador)
        self.stdout.write('Abre este enlace local antes de 5 minutos. Solo se puede utilizar una vez:')
        self.stdout.write(f"http://localhost:{options['puerto']}/desarrollo/bibliotecario/{token}/")
