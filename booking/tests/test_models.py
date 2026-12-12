from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError

from ..models import Equipment, Reservation

User = get_user_model()


class ReservationModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user1 = User.objects.create_user(username="danil", password="Test12345")
        cls.user2 = User.objects.create_user(username="roman", password="Test12345")

        cls.eq1 = Equipment.objects.create(name="Ноутбук", inventory_number="NB-01")
        cls.eq2 = Equipment.objects.create(name="Проектор", inventory_number="PR-01")

        cls.start = timezone.make_aware(datetime(2030, 1, 15, 10))
        cls.end = cls.start + timedelta(hours=2)
        cls.later = cls.end + timedelta(hours=1)

        # исходная бронь пользователя с 10:00 до 12:00
        cls.booking = Reservation.objects.create(
            user=cls.user1, equipment=cls.eq1,
            start=cls.start, end=cls.end, purpose="Лабораторная работа"
        )

    def test_valid_booking(self):
        booking = Reservation(
            user=self.user1, equipment=self.eq1,
            start=self.later, end=self.later + timedelta(hours=1), purpose="Измерения"
        )
        booking.full_clean()
        booking.save()

        self.assertTrue(Reservation.objects.filter(pk=booking.pk).exists())
        self.assertEqual(Reservation.objects.get(pk=booking.pk).equipment, self.eq1)
        self.assertEqual(Reservation.objects.count(), 2)

    def test_invalid_time(self):
        booking = Reservation(
            user=self.user1, equipment=self.eq1,
            start=self.end, end=self.start, purpose="Измерения"
        )
        with self.assertRaises(ValidationError):
            booking.full_clean()

        booking.end = booking.start
        with self.assertRaises(ValidationError):
            booking.full_clean()

    def test_overlap(self):
        booking = Reservation(
            user=self.user2, equipment=self.eq1,
            start=self.start, end=self.end, purpose="Измерения"
        )
        with self.assertRaises(ValidationError):
            booking.full_clean()
        self.assertEqual(Reservation.objects.count(), 1)

    def test_touching_intervals(self):
        booking = Reservation(
            user=self.user2, equipment=self.eq1,
            start=self.end, end=self.later, purpose="Измерения"
        )
        booking.full_clean()
        booking.save()

        self.assertEqual(Reservation.objects.count(), 2)

    def test_other_equipment(self):
        booking = Reservation(
            user=self.user2, equipment=self.eq2,
            start=self.start, end=self.end, purpose="Измерения"
        )
        booking.full_clean()
        booking.save()

        self.assertEqual(Reservation.objects.filter(confirmed=True).count(), 2)
        self.assertEqual(Reservation.objects.filter(equipment=self.eq2).count(), 1)

    def test_inactive_equipment(self):
        self.eq2.is_active = False
        self.eq2.save()

        booking = Reservation(
            user=self.user1, equipment=self.eq2,
            start=self.start, end=self.end, purpose="Измерения"
        )
        with self.assertRaises(ValidationError):
            booking.full_clean()
