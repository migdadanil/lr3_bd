from datetime import date, datetime, time, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.http import HttpResponseRedirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ContactSettingsForm, ReservationForm
from .models import Equipment, Reservation, UserProfile


@login_required
def home(request):
    now = timezone.now()
    active = Equipment.objects.filter(is_active=True)
    busy_now = Reservation.objects.filter(
        confirmed=True, equipment__is_active=True
    ).filter(
        Q(start__lte=now, end__gt=now) |
        Q(issued_at__isnull=False, returned_at__isnull=True, end__lt=now)
    ).values_list("equipment_id", flat=True).distinct()
    next_reservation = Reservation.objects.filter(
        user=request.user, confirmed=True, end__gt=now
    ).select_related("equipment").order_by("start").first()
    return render(request, "booking/home.html", {
        "next_reservation": next_reservation,
        "available_now": active.exclude(pk__in=busy_now).count(),
        "active_count": active.count(),
        "my_active_count": Reservation.objects.filter(user=request.user, confirmed=True, end__gt=now).count(),
    })


@login_required
def equipment_list(request):
    items = Equipment.objects.all()
    category = request.GET.get("category", "")
    if category in dict(Equipment.CATEGORY_CHOICES):
        items = items.filter(category=category)
    q = request.GET.get("q", "").strip()
    if q:
        items = items.filter(Q(name__icontains=q) | Q(inventory_number__icontains=q))
    return render(request, "booking/equipment.html", {
        "items": items,
        "categories": Equipment.CATEGORY_CHOICES,
        "category_selected": category,
        "q": q,
    })


@login_required
def schedule(request):
    # Show the current week by default, with an option to browse other weeks.
    now = timezone.localdate()
    raw_week = request.GET.get("week", "")
    try:
        picked = date.fromisoformat(raw_week) if raw_week else now
    except ValueError:
        picked = now
    monday = picked - timedelta(days=picked.weekday())
    week_end = monday + timedelta(days=7)

    equipment = list(Equipment.objects.filter(is_active=True).order_by("name", "pk"))
    selected = request.GET.get("equipment", "all")
    if selected != "all" and not any(str(e.pk) == selected for e in equipment):
        selected = "all"

    # The weekly list always contains bookings of every piece of equipment.
    weekly_bookings = list(Reservation.objects.filter(
        confirmed=True,
        start__lt=timezone.make_aware(datetime.combine(week_end, time.min)),
        end__gt=timezone.make_aware(datetime.combine(monday, time.min)),
    ).select_related("user", "equipment").order_by("start", "pk"))

    # The grid can show one device or all devices at the same time.
    grid_bookings = (
        weekly_bookings if selected == "all"
        else [item for item in weekly_bookings if str(item.equipment_id) == selected]
    )

    days = []
    for i in range(7):
        day = monday + timedelta(days=i)
        start_day = timezone.make_aware(datetime.combine(day, time(8)))
        end_day = timezone.make_aware(datetime.combine(day, time(20)))
        portions = []
        for entry in grid_bookings:
            top_dt = max(entry.start, start_day)
            bottom_dt = min(entry.end, end_day)
            if top_dt >= bottom_dt:
                continue
            portions.append((entry, top_dt, bottom_dt))
        portions.sort(key=lambda part: (part[1], part[2], part[0].pk))

        # Parallel devices may be booked simultaneously: place overlapping
        # bookings in separate lanes so they do not cover each other.
        overlapping_groups = []
        group = []
        group_end = None
        for portion in portions:
            if group and portion[1] >= group_end:
                overlapping_groups.append(group)
                group = []
                group_end = None
            group.append(portion)
            group_end = max(group_end, portion[2]) if group_end else portion[2]
        if group:
            overlapping_groups.append(group)

        day_items = []
        for group in overlapping_groups:
            lane_ends = []
            placed = []
            for entry, top_dt, bottom_dt in group:
                lane = next((idx for idx, end in enumerate(lane_ends) if end <= top_dt), None)
                if lane is None:
                    lane = len(lane_ends)
                    lane_ends.append(bottom_dt)
                else:
                    lane_ends[lane] = bottom_dt
                placed.append((entry, top_dt, bottom_dt, lane))

            lane_count = len(lane_ends)
            for entry, top_dt, bottom_dt, lane in placed:
                top = (top_dt - start_day).total_seconds() / 3600 * 52
                height = (bottom_dt - top_dt).total_seconds() / 3600 * 52
                day_items.append({
                    "item": entry,
                    "top": round(top, 1),
                    "height": round(max(height, 25), 1),
                    "left": round(100 * lane / lane_count, 3),
                    "width": round(100 / lane_count, 3),
                    "compact": height < 44 or lane_count >= 3,
                    "mine": entry.user_id == request.user.pk,
                    "short_start": timezone.localtime(top_dt).strftime("%H:%M"),
                    "short_end": timezone.localtime(bottom_dt).strftime("%H:%M"),
                })
        days.append({"date": day, "iso": day.isoformat(), "events": day_items, "today": day == now})

    params = {"equipment": selected}
    return render(request, "booking/schedule.html", {
        "days": days,
        "equipment": equipment,
        "selected": selected,
        "monday_iso": monday.isoformat(),
        "week_label": f"{monday:%d.%m} — {(week_end - timedelta(days=1)):%d.%m}",
        "previous_week": "?" + urlencode({**params, "week": (monday - timedelta(days=7)).isoformat()}),
        "next_week": "?" + urlencode({**params, "week": week_end.isoformat()}),
        "hours": list(range(8, 20)),
        "public_bookings": weekly_bookings,
        "week_count": len(weekly_bookings),
        "my_week_count": sum(item.user_id == request.user.pk for item in weekly_bookings),
    })


def _owned_reservations(request):
    """Never allow list filtering to widen the per-user ownership constraint."""
    items = Reservation.objects.filter(user=request.user).select_related("equipment")
    equipment = request.GET.get("equipment", "")
    if equipment.isdigit():
        items = items.filter(equipment_id=int(equipment))
    selected_date = request.GET.get("date", "")
    if selected_date:
        try:
            parsed = date.fromisoformat(selected_date)
        except ValueError:
            parsed = None
        if parsed:
            items = items.filter(start__date=parsed)
    state = request.GET.get("status", "")
    if state == "active":
        items = items.filter(confirmed=True, end__gt=timezone.now())
    elif state == "cancelled":
        items = items.filter(confirmed=False)
    elif state == "past":
        items = items.filter(confirmed=True, end__lte=timezone.now())
    return items.order_by("-start")


@login_required
def reservation_list(request):
    return render(request, "booking/reservations.html", {
        "items": _owned_reservations(request), "equipment": Equipment.objects.all(),
        "selected_equipment": request.GET.get("equipment", ""),
        "selected_date": request.GET.get("date", ""),
        "selected_status": request.GET.get("status", ""),
        "history_only": False,
    })


@login_required
def reservation_history(request):
    items = Reservation.objects.filter(user=request.user).filter(
        Q(confirmed=False) | Q(end__lte=timezone.now())
    ).select_related("equipment").order_by("-start")
    return render(request, "booking/reservations.html", {"items": items, "history_only": True})


@login_required
def reservation_create(request):
    form = ReservationForm(request.POST or None)
    if request.method == "GET":
        selected = request.GET.get("equipment", "")
        if selected.isdigit() and Equipment.objects.filter(pk=int(selected), is_active=True).exists():
            form.initial["equipment"] = int(selected)
        # Dates from the calendar are exact. The interface will not open another date picker.
        target = timezone.localdate()
        raw = request.GET.get("date", "")
        if raw:
            try:
                target = date.fromisoformat(raw)
            except ValueError:
                pass
        selected_hour = request.GET.get("hour", "")
        selected_minute = request.GET.get("minute", "0")
        if selected_hour.isdigit() and selected_minute.isdigit():
            h, minute = int(selected_hour), int(selected_minute)
            h = min(19, max(8, h))
            minute = min(45, max(0, (minute // 15) * 15))
        else:
            local_now = timezone.localtime()
            h, minute = (max(8, local_now.hour + 1), 0)
            if h > 19:
                target += timedelta(days=1)
                h = 8
        start_time = datetime.combine(target, time(h, minute))
        end_time = start_time + timedelta(hours=1)
        form.initial["start"] = start_time.strftime("%Y-%m-%dT%H:%M")
        form.initial["end"] = end_time.strftime("%Y-%m-%dT%H:%M")
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        obj.full_clean()
        obj.save()
        messages.success(request, "Бронь создана. Она уже видна в общем расписании.")
        return HttpResponseRedirect(reverse("schedule") + "?" + urlencode({
            "equipment": obj.equipment_id,
            "week": timezone.localtime(obj.start).date().isoformat(),
        }))
    return render(request, "booking/form.html", {"form": form, "editing": False})


@login_required
def reservation_detail(request, pk):
    item = get_object_or_404(Reservation.objects.select_related("equipment"), pk=pk, user=request.user)
    return render(request, "booking/detail.html", {"item": item})


@login_required
def reservation_edit(request, pk):
    item = get_object_or_404(Reservation, pk=pk, user=request.user, confirmed=True)
    if item.issued_at and not item.returned_at:
        messages.error(request, "Выданное оборудование нельзя переносить без сотрудника лаборатории.")
        return redirect("reservation_detail", pk=item.pk)
    form = ReservationForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        messages.success(request, "Время бронирования обновлено.")
        return HttpResponseRedirect(reverse("schedule") + "?" + urlencode({
            "equipment": obj.equipment_id,
            "week": timezone.localtime(obj.start).date().isoformat(),
        }))
    return render(request, "booking/form.html", {"form": form, "editing": True, "item": item})


@login_required
@require_POST
def reservation_cancel(request, pk):
    item = get_object_or_404(Reservation, pk=pk, user=request.user, confirmed=True)
    if item.issued_at and not item.returned_at:
        messages.error(request, "Прибор уже выдан. Для отмены сначала оформите возврат у сотрудника.")
        return redirect("reservation_detail", pk=item.pk)
    item.confirmed = False
    item.full_clean()
    item.save(update_fields=["confirmed"])
    messages.success(request, "Бронирование отменено, запись осталась в истории.")
    return redirect("reservation_list")


@login_required
@require_POST
def reservation_delete(request, pk):
    item = get_object_or_404(Reservation, pk=pk, user=request.user)
    if item.issued_at and not item.returned_at:
        messages.error(request, "Нельзя удалить запись о приборе, который ещё не возвращён.")
        return redirect("reservation_detail", pk=item.pk)
    item.delete()
    messages.success(request, "Бронирование удалено из базы данных.")
    return redirect("reservation_list")


@login_required
def public_profile(request, pk):
    account = get_object_or_404(get_user_model(), pk=pk, is_active=True)
    profile = UserProfile.objects.filter(user=account).first()
    is_self = request.user.pk == account.pk
    active_items = Reservation.objects.filter(
        user=account, confirmed=True, end__gt=timezone.now()
    ).select_related("equipment").order_by("start")[:8]
    overdue_items = Reservation.objects.filter(
        user=account, confirmed=True, issued_at__isnull=False,
        returned_at__isnull=True, end__lt=timezone.now()
    ).select_related("equipment").order_by("end")[:8]
    return render(request, "booking/profile.html", {
        "account": account, "profile": profile, "is_self": is_self,
        "visible_contact": bool(profile and profile.contact and (profile.share_contact or is_self)),
        "active_items": active_items, "overdue_items": overdue_items,
    })


@login_required
def profile_settings(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    form = ContactSettingsForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Настройки контакта сохранены.")
        return redirect("public_profile", pk=request.user.pk)
    return render(request, "booking/profile_settings.html", {"form": form})
