from django.contrib.auth.hashers import make_password
from django.db import migrations


def create_test_login(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    user, created = User.objects.get_or_create(
        username='1234',
        defaults={
            'first_name': 'Usuario',
            'last_name': 'Teste',
        },
    )
    user.password = make_password('123')
    user.save()


def remove_test_login(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    User.objects.filter(username='1234').delete()


class Migration(migrations.Migration):
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(create_test_login, remove_test_login),
    ]
