from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("booking", "0002_alter_reservation_purpose"),
    ]

    operations = [
        migrations.AddField(
            model_name="reservation", name="issued_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="Фактическая выдача"),
        ),
        migrations.AddField(
            model_name="reservation", name="returned_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="Фактический возврат"),
        ),
        migrations.CreateModel(
            name="UserProfile",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                ("contact", models.CharField(blank=True, help_text="Например, университетская почта или ник в мессенджере", max_length=120, verbose_name="Контакт для связи")),
                ("share_contact", models.BooleanField(default=False, verbose_name="Показывать контакт авторизованным пользователям SLot")),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="slot_profile", to=settings.AUTH_USER_MODEL, verbose_name="Пользователь")),
            ],
            options={"verbose_name": "Профиль", "verbose_name_plural": "Профили"},
        ),
    ]
