"""Management-portal URLs.

Everything here is gated by a staff mixin in the view itself; the namespace keeps
staff routes structurally separate from the tenant-facing ones (ADR-003).
"""

from django.urls import path

from apps.accounts import views
from apps.dashboard.views import ActivityBrowser, FinancesView, MetricDetail

app_name = "manage"

urlpatterns = [
    path("", views.ManageHomeView.as_view(), name="home"),
    path("landing/", views.LandingPreferenceView.as_view(), name="home-preference"),
    path(
        "workspace/<slug:workspace>/",
        views.WorkspaceSwitchView.as_view(),
        name="workspace-switch",
    ),
    path("finances/", FinancesView.as_view(), name="finances"),
    path("activity/", ActivityBrowser.as_view(), name="activity"),
    path("dashboard/<slug:metric>/", MetricDetail.as_view(), name="dashboard-detail"),
    # Accounts
    path("accounts/", views.TenantAccountListView.as_view(), name="account-list"),
    path("accounts/new/", views.TenantAccountCreateView.as_view(), name="account-create"),
    path("accounts/<int:pk>/", views.TenantAccountDetailView.as_view(), name="account-detail"),
    path(
        "accounts/<int:pk>/toggle-active/",
        views.TenantAccountToggleActiveView.as_view(),
        name="account-toggle-active",
    ),
    path(
        "accounts/<int:pk>/resend-invite/",
        views.TenantAccountResendInviteView.as_view(),
        name="account-resend-invite",
    ),
    path(
        "accounts/<int:pk>/photo/",
        views.AccountPhotoView.as_view(),
        name="account-photo",
    ),
    path(
        "accounts/<int:pk>/photo/set/",
        views.AccountPhotoUpdateView.as_view(),
        name="account-photo-update",
    ),
    path(
        "accounts/<int:pk>/role/",
        views.TenantRoleChangeView.as_view(),
        name="account-role",
    ),
]
