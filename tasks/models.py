from django.db import models
from django.utils import timezone


class Category(models.Model):
    """
    A category for tasks (e.g. Health, Work, Study, Personal).
    Supports soft-delete via is_active flag.
    """

    name = models.CharField(max_length=100, unique=True, help_text="Category name (e.g. Health, Work, Study)")
    icon = models.CharField(max_length=20, blank=True, default="📁", help_text="Emoji icon for this category")
    color = models.CharField(
        max_length=30,
        blank=True,
        default="#6c757d",
        help_text="Badge color as CSS hex or name (e.g. #e74c3c)",
    )
    order = models.PositiveIntegerField(default=1, help_text="Display order — lower number appears first")
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive categories are hidden from task forms (soft delete)",
    )
    # Per-category timer and quote
    target_date = models.DateField(
        null=True,
        blank=True,
        help_text="Target date / timer for this category",
    )
    countdown_title = models.CharField(
        max_length=255,
        blank=True,
        default="DAYS REMAINING",
        help_text="Title for the category timer (e.g. FIT BY SUMMER, EXAM GOAL)",
    )
    countdown_subtitle = models.TextField(
        blank=True,
        help_text="Subtitle or goal description for this category timer",
    )
    quote = models.TextField(
        blank=True,
        help_text="Motivational quote specific to this category",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self):
        return f"{self.icon} {self.name}" if self.icon else self.name

    def get_countdown_info(self, today=None):
        if not self.target_date:
            return None
        if today is None:
            today = timezone.localdate()
        delta = (self.target_date - today).days
        if delta > 0:
            status = "countdown"
        elif delta == 0:
            status = "today"
        else:
            status = "passed"

        return {
            "id": f"cat_{self.id}",
            "title": self.countdown_title or f"{self.name.upper()} TARGET",
            "subtitle": self.countdown_subtitle,
            "target_date": self.target_date,
            "days_remaining": max(delta, 0),
            "raw_days": delta,
            "status": status,
            "is_final": False,
            "category_badge": f"{self.icon} {self.name}",
            "category_color": self.color,
        }


class DayOption(models.Model):
    """
    Admin-manageable recurring day schedule options (e.g. Every Day, Odd Days, Even Days, Weekends).
    """

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Option name (e.g. Every Day, Odd Days, Even Days, Weekends)",
    )
    icon = models.CharField(max_length=20, blank=True, default="📅", help_text="Emoji icon")
    legacy_code = models.CharField(
        max_length=20,
        blank=True,
        default="",
        help_text="Optional built-in code (permanent / odd / even)",
    )
    monday = models.BooleanField(default=False)
    tuesday = models.BooleanField(default=False)
    wednesday = models.BooleanField(default=False)
    thursday = models.BooleanField(default=False)
    friday = models.BooleanField(default=False)
    saturday = models.BooleanField(default=False)
    sunday = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=1, help_text="Display order — lower number appears first")
    is_active = models.BooleanField(
        default=True,
        help_text="Only active day options appear when creating or assigning a task",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Day Option"
        verbose_name_plural = "Day Options"

    def __str__(self):
        return f"{self.icon} {self.name}" if self.icon else self.name

    def matches_date(self, target_date):
        flags = (
            self.monday,
            self.tuesday,
            self.wednesday,
            self.thursday,
            self.friday,
            self.saturday,
            self.sunday,
        )
        return flags[target_date.weekday()]

    def get_days_summary(self):
        names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        flags = [
            self.monday,
            self.tuesday,
            self.wednesday,
            self.thursday,
            self.friday,
            self.saturday,
            self.sunday,
        ]
        selected = [n for n, f in zip(names, flags) if f]
        return ", ".join(selected) if selected else "No days selected"


class Task(models.Model):
    """
    A task that appears in the daily task list.

    task_type controls WHEN this task appears:
      'day_option' → managed DayOption schedule (Every Day, Odd Days, Even Days, custom)
      'permanent'  → legacy every non-Sunday day
      'odd'        → legacy Monday, Wednesday, Friday
      'even'       → legacy Tuesday, Thursday, Saturday
      'today'      → Assigned date only
      'weekday'    → Specific day of week (Monday=0 ... Sunday=6)
      'date'       → Specific calendar dates (via TaskDateAssignment)
    """

    DAY_OPTION = "day_option"
    PERMANENT = "permanent"
    ODD = "odd"
    EVEN = "even"
    TODAY = "today"
    WEEKDAY = "weekday"
    DATE = "date"

    TASK_TYPE_CHOICES = [
        (DAY_OPTION, "Day Option (Managed)"),
        (PERMANENT, "Every Day (Permanent)"),
        (ODD, "Odd Days (Mon/Wed/Fri)"),
        (EVEN, "Even Days (Tue/Thu/Sat)"),
        (TODAY, "Today Only"),
        (WEEKDAY, "Specific Weekday"),
        (DATE, "Particular Date(s)"),
    ]

    WEEKDAY_CHOICES = [
        (0, "Monday"),
        (1, "Tuesday"),
        (2, "Wednesday"),
        (3, "Thursday"),
        (4, "Friday"),
        (5, "Saturday"),
        (6, "Sunday"),
    ]

    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    ANYTIME = "anytime"

    TIME_SLOT_CHOICES = [
        (MORNING, "🌅 Morning (5:30 AM – 10:00 AM)"),
        (AFTERNOON, "☀️ Afternoon (10:00 AM – 6:00 PM)"),
        (EVENING, "🌙 Evening (6:00 PM – 10:00 PM)"),
        (ANYTIME, "⚡ All Day / Any Time"),
    ]

    title = models.CharField(max_length=255, help_text="Short name of the task")
    description = models.TextField(blank=True, help_text="Optional longer description")
    task_type = models.CharField(
        max_length=20,
        choices=TASK_TYPE_CHOICES,
        default=PERMANENT,
        help_text="Which days this task appears",
    )
    time_slot = models.CharField(
        max_length=20,
        choices=TIME_SLOT_CHOICES,
        default=ANYTIME,
        help_text="Section/time of day for this task",
    )
    weekday = models.IntegerField(
        choices=WEEKDAY_CHOICES,
        null=True,
        blank=True,
        help_text="Day of the week for Specific Weekday tasks (0=Monday, 6=Sunday)",
    )
    order = models.PositiveIntegerField(
        default=1,
        help_text="Display order — lower number appears first",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive tasks are hidden from the daily view",
    )
    repeat = models.BooleanField(
        default=False,
        help_text="For Today / Particular Date tasks: if checked, uncompleted tasks move to the next day until completed",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    category = models.ForeignKey(
        "Category",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tasks",
        help_text="Category this task belongs to (optional)",
    )
    day_option = models.ForeignKey(
        "DayOption",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tasks",
        help_text="Managed day option schedule (Every Day, Odd Days, Even Days, or custom)",
    )

    class Meta:
        ordering = ["order", "created_at"]
        verbose_name = "Task"
        verbose_name_plural = "Tasks"

    def __str__(self):
        return f"[{self.get_assignment_display()}] #{self.order} — {self.title}"

    def is_completed_on(self, target_date):
        """
        Check if this task has a completion record for a given date.
        """
        return TaskCompletion.objects.filter(task=self, date=target_date).exists()

    def is_available_on(self, target_date):
        """
        Determine whether this task is active and applicable to target_date.
        """
        if not self.is_active:
            return False

        w = target_date.weekday()

        if self.task_type in (self.DAY_OPTION, self.PERMANENT, self.ODD, self.EVEN):
            if self.day_option is not None:
                return self.day_option.is_active and self.day_option.matches_date(target_date)
            if self.task_type == self.PERMANENT:
                return w != 6
            elif self.task_type == self.ODD:
                return w in (0, 2, 4)
            elif self.task_type == self.EVEN:
                return w in (1, 3, 5)
            return False
        elif self.task_type == self.TODAY:
            return self.date_assignments.filter(date=target_date).exists()
        elif self.task_type == self.WEEKDAY:
            return self.weekday == w
        elif self.task_type == self.DATE:
            return self.date_assignments.filter(date=target_date).exists()
        return False

    def get_assignment_display(self):
        """
        Returns a friendly string describing when this task appears.
        """
        if self.day_option and self.task_type in (self.DAY_OPTION, self.PERMANENT, self.ODD, self.EVEN):
            return self.day_option.name
        if self.task_type == self.PERMANENT:
            return "Permanent"
        elif self.task_type == self.ODD:
            return "Odd (Mon/Wed/Fri)"
        elif self.task_type == self.EVEN:
            return "Even (Tue/Thu/Sat)"
        elif self.task_type == self.DAY_OPTION:
            return "Day Option (Unassigned)"
        elif self.task_type == self.TODAY:
            assignment = self.date_assignments.first()
            if assignment:
                return f"Today — {assignment.date.strftime('%d/%m/%Y')}"
            return "Today Only"
        elif self.task_type == self.WEEKDAY:
            return f"{self.get_weekday_display()}" if self.weekday is not None else "Specific Weekday"
        elif self.task_type == self.DATE:
            dates = [d.date.strftime("%d/%m/%Y") for d in self.date_assignments.all()]
            return f"Dates — {', '.join(dates)}" if dates else "Particular Date(s)"
        return self.get_task_type_display()

    def get_time_slot_icon(self):
        icons = {
            self.MORNING: "🌅",
            self.AFTERNOON: "☀️",
            self.EVENING: "🌙",
            self.ANYTIME: "⚡",
        }
        return icons.get(self.time_slot, "⚡")

    def get_time_slot_short_label(self):
        labels = {
            self.MORNING: "Morning",
            self.AFTERNOON: "Afternoon",
            self.EVENING: "Evening",
            self.ANYTIME: "Anytime",
        }
        return labels.get(self.time_slot, "Anytime")

    @classmethod
    def sync_date_tasks(cls, target_date=None):
        """
        Expire or roll over active 'today' and 'date' tasks whose assigned dates
        have already ended (< target_date).

        - repeat=False: never roll over; become inactive once no assigned date >= target_date remains.
        - repeat=True:
            - uncompleted past dates move to target_date until completed;
            - completed past dates do not roll over, and if no assigned date >= target_date remains,
              the task becomes inactive.
        """
        if target_date is None:
            target_date = timezone.localdate()

        date_tasks = (
            cls.objects.filter(is_active=True, task_type__in=[cls.TODAY, cls.DATE])
            .prefetch_related("date_assignments", "completions")
        )

        for task in date_tasks:
            assignments = list(task.date_assignments.all())
            if not assignments:
                continue

            past_dates = [a.date for a in assignments if a.date < target_date]
            if not past_dates:
                continue

            has_upcoming_or_today = any(a.date >= target_date for a in assignments)

            if not task.repeat:
                if not has_upcoming_or_today:
                    task.is_active = False
                    task.save(update_fields=["is_active"])
            else:
                completed_dates = {c.date for c in task.completions.all()}
                uncompleted_past = [d for d in past_dates if d not in completed_dates]

                if uncompleted_past:
                    TaskDateAssignment.objects.get_or_create(task=task, date=target_date)
                    TaskDateAssignment.objects.filter(
                        task=task, date__in=uncompleted_past
                    ).delete()
                elif not has_upcoming_or_today:
                    task.is_active = False
                    task.save(update_fields=["is_active"])


class TaskDateAssignment(models.Model):
    """
    Stores assigned dates for 'today' and 'date' task types.
    Enforces uniqueness per (task, date).
    """

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="date_assignments",
    )
    date = models.DateField(help_text="The date on which this task is assigned to appear")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["task", "date"],
                name="unique_task_assignment_date",
            )
        ]
        ordering = ["date"]
        verbose_name = "Task Date Assignment"
        verbose_name_plural = "Task Date Assignments"

    def __str__(self):
        return f"{self.task.title} on {self.date}"


class TaskCompletion(models.Model):
    """
    Records that a specific Task was completed on a specific date.
    """

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="completions",
    )
    date = models.DateField(help_text="The date on which this task was completed")
    completed_at = models.DateTimeField(default=timezone.now, help_text="Exact timestamp")

    class Meta:
        unique_together = ("task", "date")
        ordering = ["-date", "task__order"]
        verbose_name = "Task Completion"
        verbose_name_plural = "Task Completions"

    def __str__(self):
        return f"{self.task.title} — completed on {self.date}"


class Countdown(models.Model):
    """
    Database-driven countdown target date.
    """

    title = models.CharField(max_length=255, default="DAYS REMAINING")
    target_date = models.DateField(help_text="Target date for countdown")
    subtitle = models.TextField(blank=True, help_text="Subtitle or description of the goal")
    is_active = models.BooleanField(default=True)
    is_final = models.BooleanField(default=False, help_text="Display as a small Final Countdown card at the bottom of the page")
    order = models.PositiveIntegerField(default=1)
    category = models.ForeignKey(
        Category,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="countdowns",
        help_text="Optional category this countdown belongs to (leave empty for general)",
    )

    class Meta:
        ordering = ["order", "target_date"]
        verbose_name = "Countdown"
        verbose_name_plural = "Countdowns"

    def __str__(self):
        cat_str = f" [{self.category.name}]" if self.category else ""
        return f"{self.title}{cat_str} ({self.target_date})"

    def get_countdown_info(self, today=None):
        if today is None:
            today = timezone.localdate()
        delta = (self.target_date - today).days
        if delta > 0:
            status = "countdown"
        elif delta == 0:
            status = "today"
        else:
            status = "passed"

        return {
            "id": self.id,
            "title": self.title,
            "subtitle": self.subtitle,
            "target_date": self.target_date,
            "days_remaining": max(delta, 0),
            "raw_days": delta,
            "status": status,
            "is_final": self.is_final,
            "category_badge": f"{self.category.icon} {self.category.name}" if self.category else "",
            "category_color": self.category.color if self.category else "",
        }


class MotivationQuote(models.Model):
    """
    Database-driven motivation quote.
    """

    quote = models.TextField()
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=1)
    category = models.ForeignKey(
        Category,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="quotes",
        help_text="Optional category this quote belongs to (leave empty for general)",
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Motivation Quote"
        verbose_name_plural = "Motivation Quotes"

    def __str__(self):
        return self.quote[:50] + ("..." if len(self.quote) > 50 else "")


class Goal(models.Model):
    """
    Database-driven goal card.
    """

    icon = models.CharField(max_length=20, blank=True, help_text="Emoji or icon character")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Goal"
        verbose_name_plural = "Goals"

    def __str__(self):
        return f"{self.icon} {self.title}" if self.icon else self.title


class DisciplineSettings(models.Model):
    """
    Singleton for configurable homepage and site text.
    """

    site_title = models.CharField(max_length=255, default="Discipline Tracker")
    progress_label = models.CharField(max_length=255, default="TODAY'S PROGRESS")
    streak_label = models.CharField(max_length=255, default="DAY STREAK")
    no_tasks_text = models.CharField(max_length=255, default="No tasks found for today.")
    add_task_btn_text = models.CharField(max_length=255, default="Add Your First Task")
    all_done_text = models.CharField(max_length=255, default="All tasks complete! You're incredible today.")
    today_is_day_text = models.CharField(max_length=255, default="TODAY IS THE DAY 🎯")
    day_arrived_text = models.CharField(max_length=255, default="THE DAY HAS ARRIVED")
    footer_text = models.CharField(max_length=255, default="Stay disciplined. Every day counts. 🔥")
    sunday_title = models.CharField(max_length=255, default="SUNDAY")
    sunday_subtitle = models.CharField(max_length=255, default="REST DAY")
    sunday_quote = models.TextField(default="Rest today. Come back stronger tomorrow.")
    sunday_note = models.TextField(default="Your tasks will be ready for you Monday morning.\nYour history is safe. Your streak is protected.")
    doc_url = models.URLField(
        max_length=500,
        blank=True,
        default="https://docs.google.com/document/d/1EUy5pCKRBcIBKGc56-pm74g43KovDhhBKnOp9XN2cvw/edit?tab=t.fbdjrcr8y6u7",
        help_text="Google Docs / Resource link for homepage button",
    )
    doc_button_text = models.CharField(
        max_length=100,
        default="📄 Open Important Notes / Guide",
        help_text="Button text for the doc link",
    )
    active_category = models.ForeignKey(
        "Category",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Currently selected category filter shown on the home page (synced across all devices)",
    )
    hide_home_sections = models.BooleanField(
        default=False,
        help_text="Hide Countdown, Motivation Quotes, and Filter sections on the home page",
    )

    class Meta:
        verbose_name = "Discipline Settings"
        verbose_name_plural = "Discipline Settings"

    def __str__(self):
        return "Discipline Settings"

    @classmethod
    def get_settings(cls):
        settings_obj = cls.objects.first()
        if not settings_obj:
            settings_obj = cls.objects.create()
        return settings_obj

