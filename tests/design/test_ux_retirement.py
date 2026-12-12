"""Every UX PR must retire the old surface it replaces."""

from pathlib import Path

LEDGER = Path("docs/design/ux-retirement-ledger.md")

DELETED_TEMPLATES = (
    "templates/dashboard/home.html",
    "templates/dashboard/_attention.html",
    "templates/management/properties_workspace.html",
    "templates/management/property_navigator.html",
    "templates/management/workspace_pagination.html",
)


def test_the_ledger_records_retirements():
    text = LEDGER.read_text()
    for path in DELETED_TEMPLATES:
        assert path in text, f"{path} is not recorded in the retirement ledger"


def test_retired_templates_are_gone():
    for path in DELETED_TEMPLATES:
        assert not Path(path).exists(), f"{path} is still present after being retired"
