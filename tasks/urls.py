"""
URL patterns for the tasks application.
"""

from django.urls import path
from . import views

urlpatterns = [
    # Homepage (today's tasks)
    path("", views.home, name="home"),
    path("toggle-sections/", views.toggle_home_sections, name="toggle_home_sections"),

    # AJAX endpoints (called by JavaScript — no page reload)
    path("tasks/complete/<int:task_id>/", views.complete_task, name="complete_task"),
    path("tasks/undo/<int:task_id>/", views.undo_task, name="undo_task"),
    path("tasks/reorder/", views.reorder_tasks, name="reorder_tasks"),

    # History page
    path("history/", views.history, name="history"),

    # Task management (CRUD)
    path("manage/", views.manage_tasks, name="manage_tasks"),
    path("manage/add/", views.add_task, name="add_task"),
    path("manage/edit/<int:task_id>/", views.edit_task, name="edit_task"),
    path("manage/delete/<int:task_id>/", views.delete_task, name="delete_task"),

    # Category management (CRUD)
    path("categories/", views.manage_categories, name="manage_categories"),
    path("categories/add/", views.add_category, name="add_category"),
    path("categories/edit/<int:category_id>/", views.edit_category, name="edit_category"),
    path("categories/delete/<int:category_id>/", views.delete_category, name="delete_category"),
]

