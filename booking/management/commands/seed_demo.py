"""Fill a LOCAL database with repeatable sample content for an educational demo."""
from datetime import datetime, timedelta, time
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from booking.models import Equipment, Reservation


SAMPLES = [
    ("Цифровой осциллограф Rigol DS1054Z", "OSC-001", "measurement", "Лаборатория 317", "Измерение и анализ электрических сигналов"),
    ("Анализатор спектра Rohde & Schwarz", "SPEC-004", "measurement", "Лаборатория 317", "Исследование частотных характеристик"),
    ("3D-принтер Prusa MK4", "PRINT-017", "production", "Мастерская 317", "Изготовление экспериментальных деталей"),
    ("Кинокамера RED Komodo 6K", "CAM-014", "media", "Медиалаборатория", "Запись лабораторных и учебных материалов"),
    ("Паяльная станция Hakko FX-888D", "SOLD-007", "production", "Лаборатория 317", "Сборка и ремонт электронных модулей"),
    ("Рабочая станция Dell Precision", "PC-011", "computing", "Компьютерный класс", "Инженерные расчёты и моделирование"),
    ("Мультиметр Fluke 87V", "MULT-024", "measurement", "Лаборатория 317", "Контроль электрических параметров"),
    ("Радиосистема DJI Mic 2", "MIC-018", "media", "Медиалаборатория", "Запись звука при съёмке"),
]


class Command(BaseCommand):
    help = "Populate local development database. Creates demo logins; never use these passwords in production."

    def handle(self, *args, **kwargs):
        User = get_user_model()
        students = {}
        for username in ("d_migda", "student_mai"):
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password("DemoPass2026!")
                user.save(update_fields=["password"])
            students[username] = user
        for name, inventory, category, location, description in SAMPLES:
            Equipment.objects.update_or_create(
                inventory_number=inventory,
                defaults={"name": name, "category": category, "location": location, "description": description, "is_active": True},
            )
        # No duplicate bookings when the command is rerun.
        if not Reservation.objects.exists():
            monday = timezone.localdate() - timedelta(days=timezone.localdate().weekday())
            if monday < timezone.localdate():
                monday += timedelta(days=7)
            for day_offset, hour, hours, inv, user, purpose in [
                (0, 10, 2, "OSC-001", "d_migda", "Измерение переходных процессов"),
                (1, 12, 2, "CAM-014", "student_mai", "Запись демонстрации лабораторной работы"),
                (2, 14, 2, "PRINT-017", "d_migda", "Печать прототипа узла"),
                (3, 11, 2, "OSC-001", "student_mai", "Проверка экспериментальных данных"),
                (4, 15, 2, "SPEC-004", "d_migda", "Анализ спектра сигнала"),
            ]:
                day = monday + timedelta(days=day_offset)
                start = timezone.make_aware(datetime.combine(day, time(hour)))
                end = start + timedelta(hours=hours)
                obj = Reservation(
                    equipment=Equipment.objects.get(inventory_number=inv),
                    user=students[user], start=start, end=end,
                    purpose=purpose,
                )
                obj.full_clean()
                obj.save()
        self.stdout.write(self.style.SUCCESS("Готово: оборудование и две тестовые учётные записи созданы."))
        self.stdout.write("Только для локальной демонстрации: d_migda / DemoPass2026!  или  student_mai / DemoPass2026!")
