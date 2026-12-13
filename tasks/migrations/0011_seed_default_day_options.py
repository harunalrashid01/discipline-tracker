from django.db import migrations


def seed_day_options(apps, schema_editor):
    DayOption = apps.get_model("tasks", "DayOption")
    Task = apps.get_model("tasks", "Task")

    defaults = [
        {
            "name": "Every Day",
            "icon": "📌",
            "legacy_code": "permanent",
            "monday": True,
            "tuesday": True,
            "wednesday": True,
            "thursday": True,
            "friday": True,
            "saturday": True,
            "sunday": False,
            "order": 1,
            "is_active": True,
        },
        {
            "name": "Odd Days (Mon/Wed/Fri)",
            "icon": "🟠",
            "legacy_code": "odd",
            "monday": True,
            "tuesday": False,
            "wednesday": True,
            "thursday": False,
            "friday": True,
            "saturday": False,
            "sunday": False,
            "order": 2,
            "is_active": True,
        },
        {
            "name": "Even Days (Tue/Thu/Sat)",
            "icon": "🔵",
            "legacy_code": "even",
            "monday": False,
            "tuesday": True,
            "wednesday": False,
            "thursday": True,
            "friday": False,
            "saturday": True,
            "sunday": False,
            "order": 3,
            "is_active": True,
        },
    ]

    code_to_opt = {}
    for item in defaults:
        opt, _ = DayOption.objects.get_or_create(
            name=item["name"],
            defaults=item,
        )
        code_to_opt[item["legacy_code"]] = opt

    for code, opt in code_to_opt.items():
        Task.objects.filter(task_type=code, day_option__isnull=True).update(
            day_option=opt,
            task_type="day_option",
        )


def unseed_day_options(apps, schema_editor):
    Task = apps.get_model("tasks", "Task")
    for task in Task.objects.select_related("day_option").filter(task_type="day_option"):
        if task.day_option and task.day_option.legacy_code in ("permanent", "odd", "even"):
            task.task_type = task.day_option.legacy_code
            task.day_option = None
            task.save(update_fields=["task_type", "day_option"])


class Migration(migrations.Migration):

    dependencies = [
        ("tasks", "0010_dayoption_and_task_day_option"),
    ]

    operations = [
        migrations.RunPython(seed_day_options, reverse_code=unseed_day_options),
    ]
