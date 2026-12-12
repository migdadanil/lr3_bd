from django import forms
from .models import Equipment, Reservation


class ReservationForm(forms.ModelForm):
    start = forms.DateTimeField(
        label="Начало бронирования",
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
        widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local", "step": "60"}),
    )
    end = forms.DateTimeField(
        label="Конец бронирования",
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
        widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local", "step": "60"}),
    )

    class Meta:
        model = Reservation
        fields = ("equipment", "start", "end", "purpose")
        widgets = {
            "purpose": forms.TextInput(attrs={"placeholder": "Например, измерения для лабораторной работы"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["equipment"].queryset = Equipment.objects.filter(is_active=True)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        if self.instance and self.instance.pk and not self.is_bound:
            from django.utils import timezone
            self.initial["start"] = timezone.localtime(self.instance.start).strftime("%Y-%m-%dT%H:%M")
            self.initial["end"] = timezone.localtime(self.instance.end).strftime("%Y-%m-%dT%H:%M")


class ContactSettingsForm(forms.ModelForm):
    class Meta:
        from .models import UserProfile
        model = UserProfile
        fields = ("contact", "share_contact")
        widgets = {
            "contact": forms.TextInput(attrs={"class": "form-control", "placeholder": "Почта МАИ или ник для связи"}),
        }
