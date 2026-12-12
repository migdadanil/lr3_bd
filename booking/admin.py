from django.contrib import admin, messages
from django.utils import timezone
from .models import Equipment, Reservation, UserProfile


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("name", "inventory_number", "category", "location", "is_active")
    search_fields = ("name", "inventory_number", "location")
    list_filter = ("category", "is_active")


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("equipment", "user", "start", "end", "confirmed", "issued_at", "returned_at", "is_overdue")
    list_filter = ("confirmed", "equipment", "start", "issued_at", "returned_at")
    search_fields = ("equipment__name", "equipment__inventory_number", "user__username", "purpose")
    readonly_fields = ("created_at", "issued_at", "returned_at")
    actions = ("issue_equipment", "receive_equipment")

    @admin.action(description="Отметить фактическую выдачу оборудования")
    def issue_equipment(self, request, queryset):
        count = 0
        for item in queryset.select_related("equipment"):
            if item.confirmed and item.issued_at is None and item.returned_at is None:
                item.issued_at = timezone.now()
                item.save(update_fields=["issued_at"])
                count += 1
        self.message_user(request, f"Выдача отмечена: {count}.", messages.SUCCESS)

    @admin.action(description="Отметить фактический возврат оборудования")
    def receive_equipment(self, request, queryset):
        count = 0
        for item in queryset:
            if item.issued_at is not None and item.returned_at is None:
                item.returned_at = timezone.now()
                item.save(update_fields=["returned_at"])
                count += 1
        self.message_user(request, f"Возврат отмечен: {count}.", messages.SUCCESS)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "share_contact")
    search_fields = ("user__username", "contact")
    list_filter = ("share_contact",)
