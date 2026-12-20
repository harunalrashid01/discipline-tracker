from .models import DisciplineSettings


def site_settings(request):
    """
    Ensure DisciplineSettings singleton is available in all templates (for header Hide/Unhide state & site title).
    """
    try:
        return {"site_settings": DisciplineSettings.get_settings()}
    except Exception:
        return {"site_settings": None}
