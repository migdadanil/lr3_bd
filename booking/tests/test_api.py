from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from ..models import Equipment, Reservation

User = get_user_model()


class ReservationAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user1 = User.objects.create_user(username="danil", password="Test12345")
        cls.user2 = User.objects.create_user(username="roman", password="Test12345")

        cls.eq1 = Equipment.objects.create(name="Ноутбук", inventory_number="NB-01")
        cls.eq2 = Equipment.objects.create(name="Проектор", inventory_number="PR-01")

        cls.start = timezone.make_aware(datetime(2030, 1, 15, 10))
        cls.end = cls.start + timedelta(hours=2)

        # исходная бронь пользователя с 10:00 до 12:00
        cls.booking = Reservation.objects.create(
            user=cls.user1, equipment=cls.eq1,
            start=cls.start, end=cls.end, purpose="Лабораторная работа"
        )

    def test_api_requires_login(self):
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 403)

    def test_api_json_fields(self):
        self.client.force_login(self.user1)
        response = self.client.get(reverse("reservation_api"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [{
            "id": self.booking.pk,
            "purpose": self.booking.purpose,
            "confirmed": True
        }])

    def test_api_only_own_reservations(self):
        other = Reservation.objects.create(
            user=self.user2, equipment=self.eq2,
            start=self.start, end=self.end, purpose="Чужая бронь"
        )
        self.client.force_login(self.user1)
        response = self.client.get(reverse("reservation_api"))

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], self.booking.pk)
        self.assertNotEqual(data[0]["id"], other.pk)
