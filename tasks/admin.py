from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Category,
    Countdown,
    DayOption,
    DisciplineSettings,
    Goal,
    MotivationQuote,
    Task,
    TaskCompletion,
    TaskDateAssignment,
)


# ─── DayOption ───────────────────────────────────────────────────────────────

@admin.register(DayOption)
class DayOptionAdmin(admin.ModelAdmin):
    list_display = ["order", "icon", "name", "days_summary", "task_count", "is_active"]
    list_display_links = ["name"]
    list_editable = ["order", "is_active"]
    list_filter = ["is_active", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    search_fields = ["name"]
    ordering = ["order", "name"]

    fieldsets = (
        (None, {
            "fields": ("name", "icon", "order", "is_active"),
            "description": "Manage day options (e.g. Every Day, Odd Days, Even Days, or custom weekday combinations).",
        }),
        ("Active Days of Week", {
            "fields": ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"),
            "description": "Check the days of the week on which tasks using this option should appear.",
        }),
    )

    @admin.display(description="Days")
    def days_summary(self, obj):
        return obj.get_days_summary()

    @admin.display(description="Tasks")
    def task_count(self, obj):
        return obj.tasks.count()


# ─── Category ────────────────────────────────────────────────────────────────

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["order", "color_badge", "name", "icon", "target_date", "task_count", "is_active"]
    list_display_links = ["name"]
    list_editable = ["order", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name", "countdown_title", "quote"]
    ordering = ["order", "name"]

    fieldsets = (
        (None, {
            "fields": ("name", "icon", "color", "order", "is_active"),
            "description": (
                "Categories are used to group tasks. "
                "Set <b>is_active = False</b> to soft-delete a category "
                "(it will be hidden from the task form but not removed from the database)."
            ),
        }),
        ("Category Timer / Countdown", {
            "fields": ("countdown_title", "target_date", "countdown_subtitle"),
            "description": "Optional: custom countdown timer displayed when this category is active on the home page.",
        }),
        ("Category Motivational Quote", {
            "fields": ("quote",),
            "description": "Optional: quote displayed when this category is active on the home page.",
        }),
    )

    # ── Custom display columns ──────────────────────────────────────────────

    @admin.display(description="Color")
    def color_badge(self, obj):
        return format_html(
            '<span style="display:inline-block;width:18px;height:18px;border-radius:4px;'
            'background:{};border:1px solid #555;vertical-align:middle;"></span>',
            obj.color or "#6c757d",
        )

    @admin.display(description="Tasks")
    def task_count(self, obj):
        return obj.tasks.count()

    # ── Soft-delete actions ─────────────────────────────────────────────────

    actions = ["soft_delete_categories", "restore_categories"]

    @admin.action(description="🗑 Soft-delete selected categories (hide from task form)")
    def soft_delete_categories(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} category/categories deactivated (soft-deleted).")

    @admin.action(description="✅ Restore selected categories (make active again)")
    def restore_categories(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} category/categories restored.")

    def has_delete_permission(self, request, obj=None):
        """
        Disable the hard-delete button so soft-delete is always used.
        Allow only superusers to hard-delete.
        """
        return request.user.is_superuser


# ─── Task ─────────────────────────────────────────────────────────────────────

class TaskDateAssignmentInline(admin.TabularInline):
    model = TaskDateAssignment
    extra = 1


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["order", "title", "category_badge", "schedule_display", "day_option", "repeat", "is_active", "updated_at"]
    list_display_links = ["title"]
    list_filter = ["day_option", "task_type", "repeat", "category", "is_active", "weekday"]
    search_fields = ["title", "description"]
    list_editable = ["order", "repeat", "is_active"]
    ordering = ["order", "created_at"]
    inlines = [TaskDateAssignmentInline]

    fieldsets = (
        (None, {
            "fields": ("title", "description")
        }),
        ("Scheduling & Section", {
            "fields": ("task_type", "day_option", "weekday", "order", "repeat", "is_active"),
            "description": (
                "Select a <b>Day Option</b> (e.g. Every Day, Odd Days, Even Days, or custom) for recurring schedules, "
                "or set <b>Task type</b> to Today Only / Specific Weekday / Particular Date(s)."
            ),
        }),
        ("Category", {
            "fields": ("category",),
            "description": "Optional: assign a category to group this task.",
        }),
    )

    def save_model(self, request, obj, form, change):
        if obj.day_option is not None and obj.task_type in (
            Task.DAY_OPTION, Task.PERMANENT, Task.ODD, Task.EVEN
        ):
            obj.task_type = Task.DAY_OPTION
        elif obj.task_type in (Task.TODAY, Task.WEEKDAY, Task.DATE):
            obj.day_option = None
        super().save_model(request, obj, form, change)

    @admin.display(description="Schedule")
    def schedule_display(self, obj):
        return obj.get_assignment_display()

    @admin.display(description="Category")
    def category_badge(self, obj):
        if obj.category:
            return format_html(
                '<span style="background:{};color:#fff;padding:2px 8px;border-radius:12px;font-size:12px;">'
                "{} {}"
                "</span>",
                obj.category.color or "#6c757d",
                obj.category.icon or "",
                obj.category.name,
            )
        return "-"


# ─── TaskDateAssignment ───────────────────────────────────────────────────────

@admin.register(TaskDateAssignment)
class TaskDateAssignmentAdmin(admin.ModelAdmin):
    list_display = ["task", "date"]
    list_filter = ["date", "task__task_type"]
    search_fields = ["task__title"]
    date_hierarchy = "date"
    ordering = ["-date"]


# ─── TaskCompletion ───────────────────────────────────────────────────────────

@admin.register(TaskCompletion)
class TaskCompletionAdmin(admin.ModelAdmin):
    list_display = ["task", "date", "completed_at"]
    list_filter = ["date"]
    search_fields = ["task__title"]
    date_hierarchy = "date"
    ordering = ["-date", "task__order"]


# ─── Countdown ────────────────────────────────────────────────────────────────

@admin.register(Countdown)
class CountdownAdmin(admin.ModelAdmin):
    list_display = ["order", "title", "category", "target_date", "is_final", "subtitle", "is_active"]
    list_display_links = ["title"]
    list_editable = ["order", "is_active", "is_final"]
    list_filter = ["category", "is_active", "is_final", "target_date"]
    search_fields = ["title", "subtitle"]
    ordering = ["order", "target_date"]


# ─── MotivationQuote ──────────────────────────────────────────────────────────

@admin.register(MotivationQuote)
class MotivationQuoteAdmin(admin.ModelAdmin):
    list_display = ["order", "category", "quote_preview", "is_active"]
    list_display_links = ["quote_preview"]
    list_editable = ["order", "is_active"]
    list_filter = ["category", "is_active"]
    search_fields = ["quote"]
    ordering = ["order", "id"]

    @admin.display(description="Quote")
    def quote_preview(self, obj):
        return obj.quote[:60] + ("..." if len(obj.quote) > 60 else "")


# ─── Goal ─────────────────────────────────────────────────────────────────────

@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ["order", "icon", "title", "description", "is_active"]
    list_display_links = ["title"]
    list_editable = ["order", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["title", "description"]
    ordering = ["order", "id"]


# ─── DisciplineSettings ───────────────────────────────────────────────────────

@admin.register(DisciplineSettings)
class DisciplineSettingsAdmin(admin.ModelAdmin):
    list_display = ["__str__", "site_title", "hide_home_sections", "active_category"]
    list_editable = ["hide_home_sections"]

    def has_add_permission(self, request):
        if DisciplineSettings.objects.exists():
            return False
        return super().has_add_permission(request)

