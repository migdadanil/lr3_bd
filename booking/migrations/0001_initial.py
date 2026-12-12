from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="Equipment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120, verbose_name="Наименование")),
                ("inventory_number", models.CharField(max_length=30, unique=True, verbose_name="Инвентарный номер")),
                ("category", models.CharField(choices=[("measurement", "Измерительное"), ("computing", "Вычислительное"), ("production", "Производственное"), ("media", "Фото и видео"), ("other", "Другое")], default="other", max_length=20, verbose_name="Категория")),
                ("location", models.CharField(blank=True, max_length=100, verbose_name="Расположение")),
                ("description", models.TextField(blank=True, verbose_name="Описание")),
                ("is_active", models.BooleanField(default=True, verbose_name="Доступно для бронирования")),
            ],
            options={"verbose_name": "Оборудование", "verbose_name_plural": "Оборудование", "ordering": ("name", "inventory_number")},
        ),
        migrations.CreateModel(
            name="Reservation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("start", models.DateTimeField(verbose_name="Начало")),
                ("end", models.DateTimeField(verbose_name="Окончание")),
                ("confirmed", models.BooleanField(default=True, verbose_name="Подтверждено")),
                ("purpose", models.CharField(max_length=200, verbose_name="Цель использования")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("equipment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="reservations", to="booking.equipment", verbose_name="Оборудование")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="equipment_reservations", to=settings.AUTH_USER_MODEL, verbose_name="Пользователь")),
            ],
            options={"verbose_name": "Бронирование", "verbose_name_plural": "Бронирования", "ordering": ("start", "id")},
        ),
    ]
