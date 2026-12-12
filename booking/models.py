from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Equipment(models.Model):
    CATEGORY_CHOICES = [
        ("measurement", "Измерительное"),
        ("computing", "Вычислительное"),
        ("production", "Производственное"),
        ("media", "Фото и видео"),
        ("other", "Другое"),
    ]
    name = models.CharField("Наименование", max_length=120)
    inventory_number = models.CharField("Инвентарный номер", max_length=30, unique=True)
    category = models.CharField(
        "Категория", max_length=20, choices=CATEGORY_CHOICES, default="other"
    )
    location = models.CharField("Расположение", max_length=100, blank=True)
    description = models.TextField("Описание", blank=True)
    is_active = models.BooleanField("Доступно для бронирования", default=True)

    class Meta:
        ordering = ("name", "inventory_number")
        verbose_name = "Оборудование"
        verbose_name_plural = "Оборудование"

    def __str__(self):
        return f"{self.name} ({self.inventory_number})"


class Reservation(models.Model):
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT,
        related_name="reservations",
        verbose_name="Оборудование",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="equipment_reservations",
        verbose_name="Пользователь",
    )
    start = models.DateTimeField("Начало")
    end = models.DateTimeField("Окончание")
    confirmed = models.BooleanField("Подтверждено", default=True)
    purpose = models.CharField("Цель использования", max_length=240)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    issued_at = models.DateTimeField("Фактическая выдача", null=True, blank=True)
    returned_at = models.DateTimeField("Фактический возврат", null=True, blank=True)

    class Meta:
        ordering = ("start", "id")
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"

    def clean(self):
        super().clean()
        if self.start and self.end and self.start >= self.end:
            raise ValidationError({"end": "Время окончания должно быть позже начала."})
        if not self.confirmed or not self.equipment_id:
            return
        if not self.equipment.is_active:
            raise ValidationError("Выбранное оборудование временно недоступно.")
        if not self.start or not self.end:
            return
        overdue = type(self).objects.filter(
            equipment_id=self.equipment_id,
            confirmed=True,
            issued_at__isnull=False,
            returned_at__isnull=True,
            end__lt=timezone.now(),
        )
        if self.pk:
            overdue = overdue.exclude(pk=self.pk)
        if overdue.exists():
            raise ValidationError(
                "Прибор ещё не возвращён после предыдущей выдачи. Обратитесь к сотруднику лаборатории."
            )
        conflicts = type(self).objects.filter(
            equipment_id=self.equipment_id,
            confirmed=True,
            start__lt=self.end,
            end__gt=self.start,
        )
        if self.pk:
            conflicts = conflicts.exclude(pk=self.pk)
        if conflicts.exists():
            raise ValidationError(
                "Выбранное оборудование уже забронировано на этот период. Выберите другое время."
            )

    @property
    def is_overdue(self):
        """True only for equipment that was actually issued and not returned."""
        return bool(
            self.confirmed
            and self.issued_at
            and not self.returned_at
            and self.end < timezone.now()
        )

    def __str__(self):
        return f"{self.equipment.name} / {self.start:%d.%m %H:%M}–{self.end:%H:%M}"


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name="slot_profile",
        on_delete=models.CASCADE,
        verbose_name="Пользователь",
    )
    contact = models.CharField(
        "Контакт для связи",
        max_length=120,
        blank=True,
        help_text="Например, университетская почта или ник в мессенджере",
    )
    share_contact = models.BooleanField(
        "Показывать контакт авторизованным пользователям SLot", default=False
    )

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def __str__(self):
        return self.user.username
