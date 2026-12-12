from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from ..models import Equipment, Reservation

User = get_user_model()


class ReservationViewTests(TestCase):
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
            user=cls.user1,
            equipment=cls.eq1,
            start=cls.start,
            end=cls.end,
            purpose="Лабораторная работа",
        )

    def test_edit_access(self):
        url = reverse("reservation_edit", args=[self.booking.pk])

        self.client.force_login(self.user1)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        self.client.force_login(self.user2)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_cancel_own_booking(self):
        self.client.force_login(self.user1)
        url = reverse("reservation_cancel", args=[self.booking.pk])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Reservation.objects.filter(pk=self.booking.pk).exists())
        self.booking.refresh_from_db()
        self.assertFalse(self.booking.confirmed)

        booking = Reservation(
            user=self.user2,
            equipment=self.eq1,
            start=self.start,
            end=self.end,
            purpose="Новая бронь",
        )
        booking.full_clean()
        booking.save()
        self.assertEqual(Reservation.objects.count(), 2)
        self.assertTrue(
            Reservation.objects.filter(pk=booking.pk, confirmed=True).exists()
        )

    def test_cannot_cancel_other_booking(self):
        self.client.force_login(self.user2)
        url = reverse("reservation_cancel", args=[self.booking.pk])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)
        self.booking.refresh_from_db()
        self.assertTrue(self.booking.confirmed)

    def test_delete_requires_post(self):
        self.client.force_login(self.user1)
        url = reverse("reservation_delete", args=[self.booking.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Reservation.objects.filter(pk=self.booking.pk).exists())

        url = reverse("reservation_cancel", args=[self.booking.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)
        self.booking.refresh_from_db()
        self.assertTrue(self.booking.confirmed)

    def test_my_reservations(self):
        own = Reservation.objects.create(
            user=self.user1,
            equipment=self.eq2,
            start=self.start,
            end=self.end,
            purpose="Моя вторая бронь",
        )
        other = Reservation.objects.create(
            user=self.user2,
            equipment=self.eq1,
            start=self.end,
            end=self.later,
            purpose="Чужая бронь",
        )

        self.client.force_login(self.user1)
        response = self.client.get(reverse("reservation_list"))

        self.assertEqual(response.status_code, 200)
        items = list(response.context["items"])
        self.assertEqual(len(items), 2)
        self.assertIn(self.booking, items)
        self.assertIn(own, items)
        self.assertNotIn(other, items)

    def test_equipment_filter(self):
        Reservation.objects.create(
            user=self.user2,
            equipment=self.eq2,
            start=self.start,
            end=self.end,
            purpose="Чужая бронь",
        )
        Reservation.objects.create(
            user=self.user1,
            equipment=self.eq1,
            start=self.end,
            end=self.later,
            purpose="Моя вторая бронь",
        )

        self.client.force_login(self.user1)
        response = self.client.get(
            reverse("schedule"), {"week": "2030-01-15", "equipment": self.eq1.pk}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected"], str(self.eq1.pk))
        # общий недельный список намеренно показывает все приборы
        self.assertEqual(response.context["week_count"], 3)

    def test_invalid_time_post(self):
        self.client.force_login(self.user1)
        response = self.client.post(
            reverse("reservation_create"),
            {
                "equipment": self.eq2.pk,
                "start": "2030-01-15T12:00",
                "end": "2030-01-15T10:00",
                "purpose": "Измерения",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_overlap_post(self):
        self.client.force_login(self.user2)
        response = self.client.post(
            reverse("reservation_create"),
            {
                "equipment": self.eq1.pk,
                "start": "2030-01-15T11:00",
                "end": "2030-01-15T12:00",
                "purpose": "Измерения",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "уже забронировано")
        self.assertEqual(Reservation.objects.count(), 1)
