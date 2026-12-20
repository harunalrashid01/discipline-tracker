from datetime import date, timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from .models import (
    Countdown,
    DisciplineSettings,
    Goal,
    MotivationQuote,
    Task,
    TaskCompletion,
    TaskDateAssignment,
)
from .forms import TaskForm
from .views import get_day_type, get_tasks_for_day, is_task_available_on


class TaskAssignmentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")
        self.client = Client()
        self.client.force_login(self.user)

        # 2026-09-07 is Monday (weekday 0)
        # 2026-09-08 is Tuesday (weekday 1)
        # 2026-09-09 is Wednesday (weekday 2)
        # 2026-09-10 is Thursday (weekday 3)
        # 2026-09-11 is Friday (weekday 4)
        # 2026-09-12 is Saturday (weekday 5)
        # 2026-09-13 is Sunday (weekday 6)
        self.monday = date(2026, 9, 7)
        self.tuesday = date(2026, 9, 8)
        self.wednesday = date(2026, 9, 9)
        self.thursday = date(2026, 9, 10)
        self.friday = date(2026, 9, 11)
        self.saturday = date(2026, 9, 12)
        self.sunday = date(2026, 9, 13)

    # 1. Permanent task appears Monday
    def test_01_permanent_task_appears_monday(self):
        task = Task.objects.create(title="Permanent Task", task_type=Task.PERMANENT, order=1)
        self.assertTrue(task.is_available_on(self.monday))
        pending, completed = get_tasks_for_day("odd", self.monday)
        self.assertIn(task, pending)

    # 2. Permanent task does not appear Sunday
    def test_02_permanent_task_does_not_appear_sunday(self):
        task = Task.objects.create(title="Permanent Task", task_type=Task.PERMANENT, order=1)
        self.assertFalse(task.is_available_on(self.sunday))
        pending, completed = get_tasks_for_day("holiday", self.sunday)
        self.assertNotIn(task, pending)

    # 3. Odd task appears Monday
    def test_03_odd_task_appears_monday(self):
        task = Task.objects.create(title="Odd Task", task_type=Task.ODD, order=1)
        self.assertTrue(task.is_available_on(self.monday))
        pending, completed = get_tasks_for_day("odd", self.monday)
        self.assertIn(task, pending)

    # 4. Odd task does not appear Tuesday
    def test_04_odd_task_does_not_appear_tuesday(self):
        task = Task.objects.create(title="Odd Task", task_type=Task.ODD, order=1)
        self.assertFalse(task.is_available_on(self.tuesday))
        pending, completed = get_tasks_for_day("even", self.tuesday)
        self.assertNotIn(task, pending)

    # 5. Even task appears Tuesday
    def test_05_even_task_appears_tuesday(self):
        task = Task.objects.create(title="Even Task", task_type=Task.EVEN, order=1)
        self.assertTrue(task.is_available_on(self.tuesday))
        pending, completed = get_tasks_for_day("even", self.tuesday)
        self.assertIn(task, pending)

    # 6. Today task appears on its assigned date
    def test_06_today_task_appears_on_assigned_date(self):
        task = Task.objects.create(title="Today Task", task_type=Task.TODAY, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.monday)
        self.assertTrue(task.is_available_on(self.monday))
        pending, _ = get_tasks_for_day("odd", self.monday)
        self.assertIn(task, pending)

    # 7. Today task does not appear on the following day
    def test_07_today_task_does_not_appear_on_following_day(self):
        task = Task.objects.create(title="Today Task", task_type=Task.TODAY, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.monday)
        self.assertFalse(task.is_available_on(self.tuesday))
        pending, _ = get_tasks_for_day("even", self.tuesday)
        self.assertNotIn(task, pending)

    # 8. Specific Monday task appears Monday
    def test_08_specific_monday_task_appears_monday(self):
        task = Task.objects.create(title="Monday Task", task_type=Task.WEEKDAY, weekday=0, order=1)
        self.assertTrue(task.is_available_on(self.monday))
        pending, _ = get_tasks_for_day("odd", self.monday)
        self.assertIn(task, pending)

    # 9. Specific Monday task does not appear Tuesday
    def test_09_specific_monday_task_does_not_appear_tuesday(self):
        task = Task.objects.create(title="Monday Task", task_type=Task.WEEKDAY, weekday=0, order=1)
        self.assertFalse(task.is_available_on(self.tuesday))
        pending, _ = get_tasks_for_day("even", self.tuesday)
        self.assertNotIn(task, pending)

    # 10. Specific Sunday task appears Sunday
    def test_10_specific_sunday_task_appears_sunday(self):
        task = Task.objects.create(title="Sunday Task", task_type=Task.WEEKDAY, weekday=6, order=1)
        self.assertTrue(task.is_available_on(self.sunday))
        pending, _ = get_tasks_for_day("holiday", self.sunday)
        self.assertIn(task, pending)

    # 11. Particular-date task appears on matching date
    def test_11_particular_date_task_appears_on_matching_date(self):
        task = Task.objects.create(title="Particular Date Task", task_type=Task.DATE, order=1)
        target = date(2026, 9, 20)
        TaskDateAssignment.objects.create(task=task, date=target)
        self.assertTrue(task.is_available_on(target))
        pending, _ = get_tasks_for_day("holiday", target)
        self.assertIn(task, pending)

    # 12. Particular-date task does not appear on non-matching date
    def test_12_particular_date_task_does_not_appear_on_non_matching_date(self):
        task = Task.objects.create(title="Particular Date Task", task_type=Task.DATE, order=1)
        target = date(2026, 9, 20)
        TaskDateAssignment.objects.create(task=task, date=target)
        other_date = date(2026, 9, 21)
        self.assertFalse(task.is_available_on(other_date))
        pending, _ = get_tasks_for_day("odd", other_date)
        self.assertNotIn(task, pending)

    # 13. Multiple particular dates work
    def test_13_multiple_particular_dates_work(self):
        task = Task.objects.create(title="Multi Date Task", task_type=Task.DATE, order=1)
        d1 = date(2026, 9, 5)
        d2 = date(2026, 9, 12)
        d3 = date(2026, 9, 20)
        TaskDateAssignment.objects.create(task=task, date=d1)
        TaskDateAssignment.objects.create(task=task, date=d2)
        TaskDateAssignment.objects.create(task=task, date=d3)

        self.assertTrue(task.is_available_on(d1))
        self.assertTrue(task.is_available_on(d2))
        self.assertTrue(task.is_available_on(d3))
        self.assertFalse(task.is_available_on(date(2026, 9, 6)))

    # 14. Duplicate dates are handled
    def test_14_duplicate_dates_handled_in_form(self):
        form_data = {
            "title": "Date Task",
            "description": "Desc",
            "task_type": Task.DATE,
            "dates": "05/09/2026, 05/09/2026, 12/09/2026",
            "order": 1,
            "is_active": True,
        }
        form = TaskForm(data=form_data)
        self.assertTrue(form.is_valid())
        task = form.save()
        self.assertEqual(task.date_assignments.count(), 2)

    # 15. Sunday-specific tasks work
    def test_15_sunday_specific_tasks_work(self):
        t_today = Task.objects.create(title="Sunday Today Task", task_type=Task.TODAY, order=1)
        TaskDateAssignment.objects.create(task=t_today, date=self.sunday)

        t_weekday = Task.objects.create(title="Sunday Weekday Task", task_type=Task.WEEKDAY, weekday=6, order=2)

        t_date = Task.objects.create(title="Sunday Particular Date Task", task_type=Task.DATE, order=3)
        TaskDateAssignment.objects.create(task=t_date, date=self.sunday)

        t_perm = Task.objects.create(title="Perm Task", task_type=Task.PERMANENT, order=4)

        pending, _ = get_tasks_for_day("holiday", self.sunday)
        self.assertIn(t_today, pending)
        self.assertIn(t_weekday, pending)
        self.assertIn(t_date, pending)
        self.assertNotIn(t_perm, pending)

    # 16. Unavailable tasks cannot be completed
    def test_16_unavailable_tasks_cannot_be_completed(self):
        # Odd task on Tuesday is unavailable
        task = Task.objects.create(title="Odd Task", task_type=Task.ODD, order=1)
        today = timezone.localdate()
        # Ensure task is not available today by setting a date assignment or task_type
        if task.is_available_on(today):
            task.task_type = Task.EVEN if task.task_type == Task.ODD else Task.ODD
            task.save()

        # Try completing it
        response = self.client.post(reverse("complete_task", args=[task.id]))
        self.assertEqual(response.status_code, 400)
        json_data = response.json()
        self.assertEqual(json_data.get("status"), "error")
        self.assertEqual(json_data.get("message"), "This task is not available today.")

    # 17. Completion remains unique per task/date
    def test_17_completion_remains_unique_per_task_date(self):
        task = Task.objects.create(title="Perm Task", task_type=Task.PERMANENT, order=1)
        d = date(2026, 9, 7)
        c1, created1 = TaskCompletion.objects.get_or_create(task=task, date=d)
        c2, created2 = TaskCompletion.objects.get_or_create(task=task, date=d)
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(TaskCompletion.objects.filter(task=task, date=d).count(), 1)

    # 18. History includes all assignment types
    def test_18_history_includes_all_assignment_types(self):
        # Create one task of each type
        t_perm = Task.objects.create(title="Perm", task_type=Task.PERMANENT, order=1)
        t_odd = Task.objects.create(title="Odd", task_type=Task.ODD, order=2)
        t_even = Task.objects.create(title="Even", task_type=Task.EVEN, order=3)
        t_today = Task.objects.create(title="Today", task_type=Task.TODAY, order=4)
        TaskDateAssignment.objects.create(task=t_today, date=self.monday)
        t_weekday = Task.objects.create(title="Weekday", task_type=Task.WEEKDAY, weekday=0, order=5)
        t_date = Task.objects.create(title="Date", task_type=Task.DATE, order=6)
        TaskDateAssignment.objects.create(task=t_date, date=self.monday)

        # Complete permanent and weekday task on Monday
        TaskCompletion.objects.create(task=t_perm, date=self.monday)
        TaskCompletion.objects.create(task=t_weekday, date=self.monday)

        response = self.client.get(reverse("history"))
        self.assertEqual(response.status_code, 200)
        history_list = response.context["history"]
        monday_entry = next((e for e in history_list if e["date"] == self.monday), None)
        self.assertIsNotNone(monday_entry)
        self.assertEqual(monday_entry["completed"], 2)
        # On Monday: Perm (1), Odd (1), Today (1), Weekday=0 (1), Date (1) -> Total 5
        self.assertEqual(monday_entry["total"], 5)

    # 19. Existing permanent/odd/even tasks continue working
    def test_19_existing_permanent_odd_even_tasks_work(self):
        t1 = Task.objects.create(title="Perm", task_type="permanent", order=1)
        t2 = Task.objects.create(title="Odd", task_type="odd", order=2)
        t3 = Task.objects.create(title="Even", task_type="even", order=3)

        # Mon
        p, _ = get_tasks_for_day("odd", self.monday)
        self.assertIn(t1, p)
        self.assertIn(t2, p)
        self.assertNotIn(t3, p)

        # Tue
        p, _ = get_tasks_for_day("even", self.tuesday)
        self.assertIn(t1, p)
        self.assertNotIn(t2, p)
        self.assertIn(t3, p)


class HomepageContentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")
        self.client = Client()
        self.client.force_login(self.user)
        self.today = timezone.localdate()

    # 20. Countdown is loaded from database
    def test_20_countdown_loaded_from_database(self):
        c = Countdown.objects.create(
            title="EXAM COUNTDOWN",
            target_date=self.today + timedelta(days=10),
            subtitle="Focus on preparation",
            is_active=True,
            order=1,
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "EXAM COUNTDOWN")
        self.assertContains(response, "Focus on preparation")

    # 21. Future countdown calculates correctly
    def test_21_future_countdown_calculates_correctly(self):
        c = Countdown.objects.create(
            title="FUTURE EVENT",
            target_date=self.today + timedelta(days=5),
            is_active=True,
            order=1,
        )
        info = c.get_countdown_info(self.today)
        self.assertEqual(info["status"], "countdown")
        self.assertEqual(info["days_remaining"], 5)

    # 22. Today's countdown returns correct status
    def test_22_today_countdown_returns_correct_status(self):
        c = Countdown.objects.create(
            title="TODAY EVENT",
            target_date=self.today,
            is_active=True,
            order=1,
        )
        info = c.get_countdown_info(self.today)
        self.assertEqual(info["status"], "today")
        self.assertEqual(info["days_remaining"], 0)

    # 23. Passed countdown returns correct status
    def test_23_passed_countdown_returns_correct_status(self):
        c = Countdown.objects.create(
            title="PASSED EVENT",
            target_date=self.today - timedelta(days=3),
            is_active=True,
            order=1,
        )
        info = c.get_countdown_info(self.today)
        self.assertEqual(info["status"], "passed")
        self.assertEqual(info["days_remaining"], 0)

    # 24. Multiple countdowns work
    def test_24_multiple_countdowns_work(self):
        c1 = Countdown.objects.create(
            title="EVENT 1",
            target_date=self.today + timedelta(days=10),
            order=1,
            is_active=True,
        )
        c2 = Countdown.objects.create(
            title="EVENT 2",
            target_date=self.today + timedelta(days=20),
            order=2,
            is_active=True,
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "EVENT 1")
        self.assertContains(response, "EVENT 2")
        self.assertEqual(len(response.context["countdowns"]), 2)

    # 25. Inactive countdowns are hidden
    def test_25_inactive_countdowns_hidden(self):
        c = Countdown.objects.create(
            title="HIDDEN EVENT",
            target_date=self.today + timedelta(days=10),
            is_active=False,
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "HIDDEN EVENT")

    # 26. Changing countdown target in Admin changes homepage behavior without code changes
    def test_26_changing_countdown_target_changes_homepage(self):
        c = Countdown.objects.create(
            title="DYNAMIC TARGET",
            target_date=self.today + timedelta(days=15),
            is_active=True,
        )
        response = self.client.get(reverse("home"))
        self.assertContains(response, "15")

        # Update target
        c.target_date = self.today + timedelta(days=7)
        c.save()

        response2 = self.client.get(reverse("home"))
        self.assertContains(response2, "7")

    # 27. Active motivation quote appears
    def test_27_active_motivation_quote_appears(self):
        quote = MotivationQuote.objects.create(
            quote="Consistency is the key to mastery.",
            is_active=True,
            order=1,
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Consistency is the key to mastery.")

    # 28. Inactive motivation quote does not appear
    def test_28_inactive_motivation_quote_does_not_appear(self):
        quote = MotivationQuote.objects.create(
            quote="This quote is hidden.",
            is_active=False,
            order=1,
        )
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, "This quote is hidden.")

    # 29. Active goals appear
    def test_29_active_goals_appear(self):
        goal = Goal.objects.create(
            icon="🎯",
            title="Read 20 pages",
            description="Daily reading habit",
            is_active=True,
            order=1,
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Read 20 pages")
        self.assertContains(response, "Daily reading habit")
        self.assertContains(response, "🎯")

    # 30. Inactive goals do not appear
    def test_30_inactive_goals_do_not_appear(self):
        goal = Goal.objects.create(
            icon="❌",
            title="Inactive Goal",
            is_active=False,
            order=1,
        )
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, "Inactive Goal")

    # 31. Goal ordering works
    def test_31_goal_ordering_works(self):
        g2 = Goal.objects.create(title="Second Goal", order=2, is_active=True)
        g1 = Goal.objects.create(title="First Goal", order=1, is_active=True)
        response = self.client.get(reverse("home"))
        goals_in_context = list(response.context["goals"])
        self.assertEqual(goals_in_context, [g1, g2])

    # 32. Homepage does not crash if there are no countdowns
    def test_32_homepage_does_not_crash_without_countdowns(self):
        Countdown.objects.all().delete()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    # 33. Homepage does not crash if there are no quotes
    def test_33_homepage_does_not_crash_without_quotes(self):
        MotivationQuote.objects.all().delete()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    # 34. Homepage does not crash if there are no goals
    def test_34_homepage_does_not_crash_without_goals(self):
        Goal.objects.all().delete()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    # 35. Final Countdown renders at the bottom
    def test_35_final_countdown_renders_at_bottom(self):
        Countdown.objects.create(
            title="FINAL COUNTDOWN",
            target_date=date(2026, 12, 31),
            subtitle="Yearly Target",
            is_final=True,
            is_active=True,
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "FINAL COUNTDOWN")
        self.assertContains(response, "Yearly Target")
        self.assertContains(response, "DAYS LEFT")


class TimeSlotTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")
        self.client = Client()
        self.client.force_login(self.user)

    def test_time_slot_helper_morning(self):
        from datetime import datetime
        from tasks.views import get_current_time_slot
        dt = datetime(2026, 9, 7, 7, 30)  # 7:30 AM
        self.assertEqual(get_current_time_slot(dt), "morning")

    def test_time_slot_helper_afternoon(self):
        from datetime import datetime
        from tasks.views import get_current_time_slot
        dt = datetime(2026, 9, 7, 14, 0)  # 2:00 PM
        self.assertEqual(get_current_time_slot(dt), "afternoon")

    def test_time_slot_helper_evening(self):
        from datetime import datetime
        from tasks.views import get_current_time_slot
        dt = datetime(2026, 9, 7, 20, 15)  # 8:15 PM
        self.assertEqual(get_current_time_slot(dt), "evening")

    def test_task_time_slot_persistence_and_form(self):
        form_data = {
            "title": "Morning Routine",
            "description": "Meditate and exercise",
            "task_type": Task.PERMANENT,
            "time_slot": Task.MORNING,
            "order": 1,
            "is_active": True,
        }
        form = TaskForm(data=form_data)
        self.assertTrue(form.is_valid())
        task = form.save()
        self.assertEqual(task.time_slot, Task.MORNING)
        self.assertEqual(task.get_time_slot_icon(), "🌅")
        self.assertEqual(task.get_time_slot_short_label(), "Morning")

    def test_home_page_includes_time_slot_tabs(self):
        t1 = Task.objects.create(title="Morning Meditation", task_type=Task.PERMANENT, time_slot=Task.MORNING, order=1)
        t2 = Task.objects.create(title="Afternoon Deep Work", task_type=Task.PERMANENT, time_slot=Task.AFTERNOON, order=2)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("current_time_slot", response.context)
        self.assertContains(response, 'data-time-slot="morning"')
        self.assertContains(response, 'data-time-slot="afternoon"')
        self.assertContains(response, "ACTIVE NOW")
        self.assertContains(response, "All Tasks")


class DateTaskRepeatAndAutoExpireTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")
        self.client = Client()
        self.client.force_login(self.user)
        self.day1 = date(2026, 12, 7)
        self.day2 = date(2026, 12, 8)
        self.day3 = date(2026, 12, 9)
        self.day4 = date(2026, 12, 10)

    def test_today_task_repeat_no_uncompleted_becomes_inactive_next_day(self):
        task = Task.objects.create(title="One-day task", task_type=Task.TODAY, repeat=False, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.day1)

        pending, _ = get_tasks_for_day("odd", self.day1)
        self.assertIn(task, pending)

        # Next day: should NOT move, should become inactive
        pending_d2, completed_d2 = get_tasks_for_day("even", self.day2)
        task.refresh_from_db()
        self.assertFalse(task.is_active)
        self.assertNotIn(task, pending_d2)
        self.assertNotIn(task, completed_d2)
        self.assertFalse(TaskDateAssignment.objects.filter(task=task, date=self.day2).exists())

    def test_today_task_repeat_no_completed_stays_today_then_inactive_next_day(self):
        task = Task.objects.create(title="Completed one-day task", task_type=Task.TODAY, repeat=False, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.day1)
        TaskCompletion.objects.create(task=task, date=self.day1)

        # Same day: still active & shown in completed
        _, completed_d1 = get_tasks_for_day("odd", self.day1)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, completed_d1)

        # Next day: becomes inactive
        pending_d2, completed_d2 = get_tasks_for_day("even", self.day2)
        task.refresh_from_db()
        self.assertFalse(task.is_active)
        self.assertNotIn(task, pending_d2)
        self.assertNotIn(task, completed_d2)

    def test_today_task_repeat_yes_uncompleted_moves_day_by_day_until_completed(self):
        task = Task.objects.create(title="Carry-over today task", task_type=Task.TODAY, repeat=True, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.day1)

        # Day 2 (uncompleted on Day 1) -> moves to Day 2
        pending_d2, _ = get_tasks_for_day("even", self.day2)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, pending_d2)
        self.assertTrue(TaskDateAssignment.objects.filter(task=task, date=self.day2).exists())

        # Day 4 (skipped Day 3, still uncompleted) -> moves to Day 4
        pending_d4, _ = get_tasks_for_day("even", self.day4)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, pending_d4)

        # Complete on Day 4
        TaskCompletion.objects.create(task=task, date=self.day4)
        _, completed_d4 = get_tasks_for_day("even", self.day4)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, completed_d4)

        # Day 5 -> becomes inactive
        day5 = self.day4 + timedelta(days=1)
        pending_d5, completed_d5 = get_tasks_for_day("odd", day5)
        task.refresh_from_db()
        self.assertFalse(task.is_active)
        self.assertNotIn(task, pending_d5)
        self.assertNotIn(task, completed_d5)

    def test_today_task_repeat_yes_completed_same_day_becomes_inactive_tomorrow(self):
        task = Task.objects.create(title="Done today repeat task", task_type=Task.TODAY, repeat=True, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.day1)
        TaskCompletion.objects.create(task=task, date=self.day1)

        # Still active on Day 1
        _, completed_d1 = get_tasks_for_day("odd", self.day1)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, completed_d1)

        # Tomorrow (Day 2): becomes inactive and does not move
        pending_d2, completed_d2 = get_tasks_for_day("even", self.day2)
        task.refresh_from_db()
        self.assertFalse(task.is_active)
        self.assertNotIn(task, pending_d2)
        self.assertNotIn(task, completed_d2)

    def test_particular_date_repeat_no_stays_active_before_date_and_expires_after(self):
        task = Task.objects.create(title="Future date no-repeat", task_type=Task.DATE, repeat=False, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.day3)

        # Day 1 & Day 2: before assigned date, stays active even though not shown
        pending_d1, _ = get_tasks_for_day("odd", self.day1)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertNotIn(task, pending_d1)

        # Day 3: appears on its assigned date
        pending_d3, _ = get_tasks_for_day("odd", self.day3)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, pending_d3)

        # Day 4: after assigned date ends, becomes inactive
        pending_d4, _ = get_tasks_for_day("even", self.day4)
        task.refresh_from_db()
        self.assertFalse(task.is_active)
        self.assertNotIn(task, pending_d4)

    def test_particular_date_repeat_yes_moves_until_completed_then_inactive(self):
        task = Task.objects.create(title="Future date repeat", task_type=Task.DATE, repeat=True, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.day2)

        # Day 1: stays active before Day 2
        get_tasks_for_day("odd", self.day1)
        task.refresh_from_db()
        self.assertTrue(task.is_active)

        # Day 2: available, not completed
        pending_d2, _ = get_tasks_for_day("even", self.day2)
        self.assertIn(task, pending_d2)

        # Day 3: moves to Day 3 since not completed on Day 2
        pending_d3, _ = get_tasks_for_day("odd", self.day3)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, pending_d3)

        # Complete on Day 3
        TaskCompletion.objects.create(task=task, date=self.day3)

        # Day 4: becomes inactive from Day 4
        pending_d4, completed_d4 = get_tasks_for_day("even", self.day4)
        task.refresh_from_db()
        self.assertFalse(task.is_active)
        self.assertNotIn(task, pending_d4)
        self.assertNotIn(task, completed_d4)

    def test_particular_date_multiple_dates_with_repeat(self):
        task = Task.objects.create(title="Multi-date repeat", task_type=Task.DATE, repeat=True, order=1)
        TaskDateAssignment.objects.create(task=task, date=self.day1)
        TaskDateAssignment.objects.create(task=task, date=self.day4)

        # Missed day1 -> rolls over to day2 without breaking day4
        pending_d2, _ = get_tasks_for_day("even", self.day2)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertIn(task, pending_d2)
        self.assertTrue(TaskDateAssignment.objects.filter(task=task, date=self.day4).exists())

        # Complete on day2 -> on day3 stays active for upcoming day4
        TaskCompletion.objects.create(task=task, date=self.day2)
        pending_d3, _ = get_tasks_for_day("odd", self.day3)
        task.refresh_from_db()
        self.assertTrue(task.is_active)
        self.assertNotIn(task, pending_d3)

        # On day4 appears again; complete on day4 -> inactive on day5
        pending_d4, _ = get_tasks_for_day("even", self.day4)
        self.assertIn(task, pending_d4)
        TaskCompletion.objects.create(task=task, date=self.day4)
        day5 = self.day4 + timedelta(days=1)
        get_tasks_for_day("odd", day5)
        task.refresh_from_db()
        self.assertFalse(task.is_active)

    def test_task_form_repeat_checkbox_and_task_form_page(self):
        response = self.client.get(reverse("add_task"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="repeat"')

        form_today = TaskForm(data={
            "title": "Form Today Repeat",
            "task_type": Task.TODAY,
            "order": 1,
            "repeat": True,
            "is_active": True,
        })
        self.assertTrue(form_today.is_valid())
        t1 = form_today.save()
        self.assertTrue(t1.repeat)
        self.assertEqual(t1.date_assignments.count(), 1)

        form_date = TaskForm(data={
            "title": "Form Date No Repeat",
            "task_type": Task.DATE,
            "dates": "15/12/2026",
            "order": 2,
            "repeat": False,
            "is_active": True,
        })
        self.assertTrue(form_date.is_valid())
        t2 = form_date.save()
        self.assertFalse(t2.repeat)
        self.assertEqual(t2.date_assignments.first().date, date(2026, 12, 15))


class DayOptionAndTaskReorderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123", is_staff=True, is_superuser=True)
        self.client = Client()
        self.client.force_login(self.user)
        self.monday = date(2026, 12, 14)    # Monday
        self.tuesday = date(2026, 12, 15)   # Tuesday
        self.saturday = date(2026, 12, 19)  # Saturday
        self.sunday = date(2026, 12, 20)    # Sunday

    def test_default_day_options_seeded_by_migration(self):
        from tasks.models import DayOption
        names = set(DayOption.objects.values_list("name", flat=True))
        self.assertIn("Every Day", names)
        self.assertIn("Odd Days (Mon/Wed/Fri)", names)
        self.assertIn("Even Days (Tue/Thu/Sat)", names)

    def test_custom_day_option_crud_and_task_assignment(self):
        from django.contrib import admin
        from tasks.models import DayOption

        self.assertIn(DayOption, admin.site._registry)

        # Create custom DayOption (Weekends: Sat + Sun)
        weekend_opt = DayOption.objects.create(
            name="Weekends Only",
            icon="🌴",
            saturday=True,
            sunday=True,
            order=10,
            is_active=True,
        )

        # Appears in Add Task form dropdown
        add_resp = self.client.get(reverse("add_task"))
        self.assertEqual(add_resp.status_code, 200)
        self.assertContains(add_resp, "Weekends Only")

        # Assign a task via TaskForm using the custom DayOption
        form = TaskForm(data={
            "title": "Weekend Review",
            "task_type": f"dayopt_{weekend_opt.id}",
            "order": 1,
            "is_active": True,
        })
        self.assertTrue(form.is_valid(), form.errors)
        task = form.save()
        self.assertEqual(task.day_option, weekend_opt)
        self.assertEqual(task.task_type, Task.DAY_OPTION)

        # Available Sat & Sun, not Mon
        self.assertTrue(task.is_available_on(self.saturday))
        self.assertTrue(task.is_available_on(self.sunday))
        self.assertFalse(task.is_available_on(self.monday))

        pending_sat, _ = get_tasks_for_day("even", self.saturday)
        self.assertIn(task, pending_sat)

        # Update DayOption in Admin: add Monday, remove Sunday
        weekend_opt.monday = True
        weekend_opt.sunday = False
        weekend_opt.name = "Sat & Mon"
        weekend_opt.save()

        task.refresh_from_db()
        self.assertTrue(task.is_available_on(self.monday))
        self.assertFalse(task.is_available_on(self.sunday))
        self.assertEqual(task.get_assignment_display(), "Sat & Mon")

        # Appears in Manage Tasks under updated DayOption group
        manage_resp = self.client.get(reverse("manage_tasks"))
        self.assertEqual(manage_resp.status_code, 200)
        self.assertContains(manage_resp, "Sat &amp; Mon")
        self.assertContains(manage_resp, "Weekend Review")

        # Delete DayOption -> task unlinked & no longer appears in daily view
        weekend_opt.delete()
        task.refresh_from_db()
        self.assertIsNone(task.day_option)
        self.assertFalse(task.is_available_on(self.saturday))

    def test_reorder_tasks_persists_in_database_and_survives_refresh(self):
        import json
        from tasks.models import DayOption

        all_days = DayOption.objects.create(
            name="All 7 Days",
            monday=True, tuesday=True, wednesday=True, thursday=True,
            friday=True, saturday=True, sunday=True,
            order=99,
        )
        t1 = Task.objects.create(title="Task Alpha", task_type=Task.DAY_OPTION, day_option=all_days, order=1)
        t2 = Task.objects.create(title="Task Beta", task_type=Task.DAY_OPTION, day_option=all_days, order=2)
        t3 = Task.objects.create(title="Task Gamma", task_type=Task.DAY_OPTION, day_option=all_days, order=3)

        # Initial order on home page
        resp1 = self.client.get(reverse("home"))
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual([t.id for t in resp1.context["pending_tasks"]], [t1.id, t2.id, t3.id])
        self.assertContains(resp1, 'draggable="true"')
        self.assertContains(resp1, "Sr.")
        self.assertContains(resp1, reverse("reorder_tasks"))

        # Reorder via drag-and-drop endpoint: [t3, t1, t2]
        reorder_resp = self.client.post(
            reverse("reorder_tasks"),
            data=json.dumps({"task_ids": [t3.id, t1.id, t2.id]}),
            content_type="application/json",
        )
        self.assertEqual(reorder_resp.status_code, 200)
        self.assertEqual(reorder_resp.json()["status"], "ok")

        # Verify database orders updated
        t1.refresh_from_db()
        t2.refresh_from_db()
        t3.refresh_from_db()
        self.assertLess(t3.order, t1.order)
        self.assertLess(t1.order, t2.order)

        # Refresh home page -> order remains [t3, t1, t2]
        resp2 = self.client.get(reverse("home"))
        self.assertEqual([t.id for t in resp2.context["pending_tasks"]], [t3.id, t1.id, t2.id])

    def test_reorder_tasks_normalizes_duplicate_orders_and_handles_invalid_input(self):
        import json
        from tasks.models import DayOption

        all_days = DayOption.objects.create(
            name="All 7 Days 2",
            monday=True, tuesday=True, wednesday=True, thursday=True,
            friday=True, saturday=True, sunday=True,
            order=99,
        )
        # All start with order=1
        t1 = Task.objects.create(title="Dup 1", task_type=Task.DAY_OPTION, day_option=all_days, order=1)
        t2 = Task.objects.create(title="Dup 2", task_type=Task.DAY_OPTION, day_option=all_days, order=1)
        t3 = Task.objects.create(title="Dup 3", task_type=Task.DAY_OPTION, day_option=all_days, order=1)

        reorder_resp = self.client.post(
            reverse("reorder_tasks"),
            data=json.dumps({"task_ids": [t2.id, t3.id, t1.id]}),
            content_type="application/json",
        )
        self.assertEqual(reorder_resp.status_code, 200)

        resp = self.client.get(reverse("home"))
        self.assertEqual([t.id for t in resp.context["pending_tasks"]], [t2.id, t3.id, t1.id])

        # Invalid payload checks
        bad_resp = self.client.post(reverse("reorder_tasks"), data="not-json", content_type="application/json")
        self.assertEqual(bad_resp.status_code, 400)
        empty_resp = self.client.post(reverse("reorder_tasks"), data=json.dumps({"task_ids": []}), content_type="application/json")
        self.assertEqual(empty_resp.status_code, 400)


class HideUnhideSectionsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")
        self.client = Client()
        self.client.force_login(self.user)
        self.today = timezone.localdate()

        from tasks.models import Category
        self.category = Category.objects.create(name="Focus", icon="🎯", color="#10b981", order=1)
        self.countdown = Countdown.objects.create(
            title="BIG GOAL",
            target_date=self.today + timedelta(days=10),
            subtitle="Keep pushing",
            is_active=True,
        )
        self.final_countdown = Countdown.objects.create(
            title="FINAL GOAL",
            target_date=self.today + timedelta(days=30),
            is_final=True,
            is_active=True,
        )
        self.quote = MotivationQuote.objects.create(
            quote="Stay disciplined every single day.",
            is_active=True,
        )
        self.task = Task.objects.create(title="My Daily Task", task_type=Task.TODAY, category=self.category, order=1)
        TaskDateAssignment.objects.create(task=self.task, date=self.today)

    def test_hide_and_unhide_persists_in_database_and_controls_all_three_sections(self):
        # 1. Default state: sections visible, header shows "Hide"
        resp1 = self.client.get(reverse("home"))
        self.assertEqual(resp1.status_code, 200)
        self.assertContains(resp1, "Hide")
        self.assertContains(resp1, "BIG GOAL")
        self.assertContains(resp1, "FINAL GOAL")
        self.assertContains(resp1, "Stay disciplined every single day.")
        self.assertContains(resp1, "Filter by Category")
        self.assertContains(resp1, "My Daily Task")

        # 2. Click Hide -> saves hide_home_sections=True in DB
        toggle_resp = self.client.post(reverse("toggle_home_sections"), {"next": reverse("home")}, follow=True)
        self.assertEqual(toggle_resp.status_code, 200)

        settings_obj = DisciplineSettings.get_settings()
        self.assertTrue(settings_obj.hide_home_sections)

        # 3. Sections are hidden, header shows "Unhide", tasks remain visible
        self.assertContains(toggle_resp, "Unhide")
        self.assertNotContains(toggle_resp, "BIG GOAL")
        self.assertNotContains(toggle_resp, "FINAL GOAL")
        self.assertNotContains(toggle_resp, "Stay disciplined every single day.")
        self.assertNotContains(toggle_resp, "Filter by Category")
        self.assertContains(toggle_resp, "My Daily Task")

        # 4. Simulate page refresh / new client session -> setting persists from DB
        fresh_client = Client()
        fresh_client.force_login(self.user)
        refresh_resp = fresh_client.get(reverse("home"))
        self.assertContains(refresh_resp, "Unhide")
        self.assertNotContains(refresh_resp, "BIG GOAL")
        self.assertNotContains(refresh_resp, "Stay disciplined every single day.")
        self.assertNotContains(refresh_resp, "Filter by Category")

        # 5. Click Unhide -> saves hide_home_sections=False in DB, all 3 sections return
        unhide_resp = fresh_client.post(reverse("toggle_home_sections"), {"next": reverse("home")}, follow=True)
        self.assertEqual(unhide_resp.status_code, 200)

        settings_obj.refresh_from_db()
        self.assertFalse(settings_obj.hide_home_sections)

        self.assertContains(unhide_resp, "Hide")
        self.assertContains(unhide_resp, "BIG GOAL")
        self.assertContains(unhide_resp, "FINAL GOAL")
        self.assertContains(unhide_resp, "Stay disciplined every single day.")
        self.assertContains(unhide_resp, "Filter by Category")
        self.assertContains(unhide_resp, "My Daily Task")


