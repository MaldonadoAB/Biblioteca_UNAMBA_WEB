from django.apps import AppConfig


class AppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'app'

    def ready(self):
        # usuario no tiene columna last_login. Conservar la actualización
        # estándar únicamente para auth.User, utilizado por /admin/.
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import update_last_login
        from django.contrib.auth.signals import user_logged_in

        user_logged_in.disconnect(dispatch_uid='update_last_login')
        user_logged_in.connect(
            update_last_login,
            sender=get_user_model(),
            dispatch_uid='update_last_login',
        )
