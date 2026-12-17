"""Responsibility URLs, mounted under ``/manage/``.

Namespaced ``responsibilities``: a property's bills are edited from the property
screen, and the ledger points back to them rather than growing its own copy.
"""

from django.urls import path
from django.views.generic import RedirectView

from apps.responsibilities import views

app_name = "responsibilities"

urlpatterns = [
    path("recoveries/", views.ResponsibilityOverviewView.as_view(), name="overview"),
    path(
        "responsibilities/",
        RedirectView.as_view(pattern_name="responsibilities:overview", query_string=True),
        name="legacy-overview",
    ),
    path(
        "properties/<int:pk>/responsibilities/new/",
        views.ResponsibilityCreateView.as_view(),
        name="responsibility-create",
    ),
    path(
        "responsibilities/<int:pk>/edit/",
        views.ResponsibilityUpdateView.as_view(),
        name="responsibility-update",
    ),
    path(
        "responsibilities/<int:pk>/cycles/new/",
        views.CycleStageView.as_view(),
        name="cycle-stage",
    ),
    path(
        "responsibilities/cycles/<int:pk>/shares/",
        views.CycleSharesView.as_view(),
        name="cycle-shares",
    ),
    # The live calculation behind the shares screen: a preview, never a write.
    path(
        "responsibilities/cycles/<int:pk>/shares/calculate/",
        views.CycleShareCalculateView.as_view(),
        name="cycle-shares-calculate",
    ),
]
