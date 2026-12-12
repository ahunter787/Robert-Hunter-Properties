"""Small URL-based local navigation. Never an authorization mechanism."""

from urllib.parse import urlencode


def section_navigation(path, sections, selected, **context):
    return [
        {
            "label": label,
            "active": key == selected,
            "url": path + "?" + urlencode({**context, "section": key}),
        }
        for key, label in sections
    ]


STAFF_WORKSPACE_SESSION_KEY = "rhp.staff_workspace"
STAFF_WORKSPACES = ("business", "operations")


def selected_staff_workspace(request):
    """The shell the staff member is currently in, independent of the current record."""
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return "operations"
    if not user.is_superuser:
        return "operations"
    session = getattr(request, "session", None)
    workspace = session.get(STAFF_WORKSPACE_SESSION_KEY) if session is not None else None
    if workspace not in STAFF_WORKSPACES:
        workspace = "business" if user.landing_workspace == "BUSINESS" else "operations"
    return workspace


def set_staff_workspace(request, workspace):
    if workspace not in STAFF_WORKSPACES:
        raise ValueError("Unknown staff workspace.")
    request.session[STAFF_WORKSPACE_SESSION_KEY] = workspace
