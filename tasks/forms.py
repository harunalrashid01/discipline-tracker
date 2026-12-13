from datetime import datetime
from django import forms
from django.utils import timezone
from .models import Category, DayOption, Task, TaskDateAssignment


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = [
            "name",
            "icon",
            "color",
            "order",
            "countdown_title",
            "target_date",
            "countdown_subtitle",
            "quote",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-input",
                "placeholder": "e.g. Health, Work, Study",
            }),
            "icon": forms.TextInput(attrs={
                "class": "form-input",
                "placeholder": "e.g. 💪 or 📚",
            }),
            "color": forms.TextInput(attrs={
                "class": "form-input",
                "type": "color",
            }),
            "order": forms.NumberInput(attrs={"class": "form-input", "min": 1}),
            "countdown_title": forms.TextInput(attrs={
                "class": "form-input",
                "placeholder": "e.g. HEALTH & FITNESS TARGET, EXAM GOAL",
            }),
            "target_date": forms.DateInput(attrs={
                "class": "form-input",
                "type": "date",
            }),
            "countdown_subtitle": forms.TextInput(attrs={
                "class": "form-input",
                "placeholder": "e.g. 10kg weight loss goal, Complete 5 subjects",
            }),
            "quote": forms.Textarea(attrs={
                "class": "form-input",
                "rows": 3,
                "placeholder": "e.g. Take care of your body. It's the only place you have to live.",
            }),
            "is_active": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
        }
        labels = {
            "name": "Category Name",
            "icon": "Icon (emoji)",
            "color": "Badge Color",
            "order": "Display Order",
            "countdown_title": "Timer / Countdown Title",
            "target_date": "Target Date (Timer)",
            "countdown_subtitle": "Timer Subtitle / Goal Description",
            "quote": "Motivational Quote for this Category",
            "is_active": "Active (visible in task form & home filter)",
        }



class ScheduleChoiceField(forms.ChoiceField):
    """
    ChoiceField that accepts dynamic DayOption IDs ('dayopt_<id>'), fixed date modes
    ('today', 'weekday', 'date'), and legacy codes ('permanent', 'odd', 'even').
    """

    def valid_value(self, value):
        if value in (Task.PERMANENT, Task.ODD, Task.EVEN, Task.TODAY, Task.WEEKDAY, Task.DATE, Task.DAY_OPTION):
            return True
        if isinstance(value, str) and value.startswith("dayopt_"):
            try:
                opt_id = int(value.split("_", 1)[1])
                return DayOption.objects.filter(id=opt_id).exists()
            except (ValueError, TypeError):
                return False
        return super().valid_value(value)


class TaskForm(forms.ModelForm):
    task_type = ScheduleChoiceField(
        label="Appears On",
        widget=forms.Select(attrs={"class": "form-input", "id": "id_task_type"}),
    )
    dates = forms.CharField(
        required=False,
        label="Particular Date(s)",
        help_text="Enter dates in DD/MM/YYYY format, separated by commas (e.g. 05/09/2026, 12/09/2026)",
        widget=forms.TextInput(attrs={
            "class": "form-input",
            "placeholder": "e.g. 05/09/2026, 12/09/2026",
            "id": "id_dates",
        }),
    )

    class Meta:
        model = Task
        fields = ["title", "description", "weekday", "category", "order", "repeat", "is_active"]
        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-input",
                "placeholder": "e.g. Learn English for 30 minutes",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-input",
                "rows": 3,
                "placeholder": "Optional details about this task...",
            }),
            "weekday": forms.Select(attrs={"class": "form-input", "id": "id_weekday"}),
            "category": forms.Select(attrs={"class": "form-input", "id": "id_category"}),
            "order": forms.NumberInput(attrs={"class": "form-input", "min": 1}),
            "repeat": forms.CheckboxInput(attrs={"class": "form-checkbox", "id": "id_repeat"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
        }
        labels = {
            "title": "Task Title",
            "description": "Description (optional)",
            "weekday": "Specific Weekday",
            "category": "Category",
            "order": "Display Order",
            "repeat": "Repeat (move to next day until completed)",
            "is_active": "Active (visible in daily view)",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Reorder fields so task_type ("Appears On") stays right after description
        field_order = ["title", "description", "task_type", "weekday", "dates", "category", "order", "repeat", "is_active"]
        self.order_fields([f for f in field_order if f in self.fields])

        active_options = list(DayOption.objects.filter(is_active=True).order_by("order", "name"))
        choices = [(f"dayopt_{opt.id}", str(opt)) for opt in active_options]
        choices.extend([
            (Task.TODAY, "⚡ Today Only"),
            (Task.WEEKDAY, "📅 Specific Weekday"),
            (Task.DATE, "🗓️ Particular Date(s)"),
        ])

        if self.instance and self.instance.pk:
            if self.instance.day_option_id and self.instance.task_type in (
                Task.DAY_OPTION, Task.PERMANENT, Task.ODD, Task.EVEN
            ):
                opt = self.instance.day_option
                key = f"dayopt_{opt.id}"
                if not any(c[0] == key for c in choices):
                    choices.insert(0, (key, f"{opt} (Inactive)"))
                self.fields["task_type"].initial = key
            elif self.instance.task_type in (Task.TODAY, Task.WEEKDAY, Task.DATE):
                self.fields["task_type"].initial = self.instance.task_type
            else:
                legacy_key = self.instance.task_type
                if not any(c[0] == legacy_key for c in choices):
                    choices.insert(0, (legacy_key, self.instance.get_assignment_display()))
                self.fields["task_type"].initial = legacy_key

            if self.instance.task_type == Task.DATE:
                assigned_dates = self.instance.date_assignments.values_list("date", flat=True).order_by("date")
                formatted = [d.strftime("%d/%m/%Y") for d in assigned_dates]
                self.fields["dates"].initial = ", ".join(formatted)
        elif active_options:
            self.fields["task_type"].initial = f"dayopt_{active_options[0].id}"
        else:
            self.fields["task_type"].initial = Task.TODAY

        self.fields["task_type"].choices = choices

        if "time_slot" in self.fields:
            self.fields["time_slot"].required = False
            self.fields["time_slot"].initial = Task.ANYTIME
        # Only show active categories; make it optional
        if "category" in self.fields:
            self.fields["category"].queryset = Category.objects.filter(is_active=True)
            self.fields["category"].required = False
            self.fields["category"].empty_label = "— No Category —"

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get("time_slot"):
            cleaned_data["time_slot"] = Task.ANYTIME

        selected = cleaned_data.get("task_type")
        resolved_type = selected
        resolved_opt = None

        if isinstance(selected, str) and selected.startswith("dayopt_"):
            try:
                opt_id = int(selected.split("_", 1)[1])
                resolved_opt = DayOption.objects.filter(id=opt_id).first()
            except (ValueError, TypeError):
                resolved_opt = None
            if not resolved_opt:
                self.add_error("task_type", "Please select a valid day option.")
            resolved_type = Task.DAY_OPTION
        elif selected in (Task.PERMANENT, Task.ODD, Task.EVEN):
            opt = DayOption.objects.filter(legacy_code=selected, is_active=True).first()
            if opt:
                resolved_type = Task.DAY_OPTION
                resolved_opt = opt

        cleaned_data["resolved_task_type"] = resolved_type
        cleaned_data["resolved_day_option"] = resolved_opt

        weekday = cleaned_data.get("weekday")
        dates_raw = cleaned_data.get("dates")

        if resolved_type == Task.WEEKDAY:
            if weekday is None or weekday == "":
                self.add_error("weekday", "Please select a weekday for Specific Weekday tasks.")
        elif resolved_type == Task.DATE:
            if not dates_raw or not dates_raw.strip():
                self.add_error("dates", "Please provide at least one date in DD/MM/YYYY format.")
            else:
                parsed_dates = set()
                raw_parts = [p.strip() for p in dates_raw.replace(";", ",").split(",") if p.strip()]
                if not raw_parts:
                    self.add_error("dates", "Please provide at least one date in DD/MM/YYYY format.")
                for part in raw_parts:
                    try:
                        dt = datetime.strptime(part, "%d/%m/%Y").date()
                        parsed_dates.add(dt)
                    except ValueError:
                        self.add_error("dates", f"Invalid date format: '{part}'. Please use DD/MM/YYYY (e.g. 05/09/2026).")
                cleaned_data["parsed_dates"] = sorted(list(parsed_dates))
        return cleaned_data

    def save(self, commit=True):
        task = super().save(commit=False)
        task_type = self.cleaned_data.get("resolved_task_type", Task.DAY_OPTION)
        day_option = self.cleaned_data.get("resolved_day_option")
        task.task_type = task_type
        task.day_option = day_option
        parsed_dates = self.cleaned_data.get("parsed_dates", [])

        def save_m2m():
            if task_type == Task.TODAY:
                task.weekday = None
                task.day_option = None
                task.save(update_fields=["weekday", "day_option"])
                if task.is_active or not task.date_assignments.exists():
                    today = timezone.localdate()
                    task.date_assignments.exclude(date=today).delete()
                    TaskDateAssignment.objects.get_or_create(task=task, date=today)
            elif task_type == Task.DATE:
                task.weekday = None
                task.day_option = None
                task.save(update_fields=["weekday", "day_option"])
                task.date_assignments.exclude(date__in=parsed_dates).delete()
                for d in parsed_dates:
                    TaskDateAssignment.objects.get_or_create(task=task, date=d)
            elif task_type == Task.WEEKDAY:
                task.repeat = False
                task.day_option = None
                task.save(update_fields=["repeat", "day_option"])
                task.date_assignments.all().delete()
            else:
                task.weekday = None
                task.repeat = False
                task.save(update_fields=["weekday", "repeat"])
                task.date_assignments.all().delete()

        if commit:
            task.save()
            save_m2m()
        else:
            self.save_m2m = save_m2m

        return task

