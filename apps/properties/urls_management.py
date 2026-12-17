"""Portfolio management URLs, mounted under ``/manage/``.

Namespaced ``portfolio`` rather than reusing ``manage``: two ``include()`` calls
sharing one namespace would leave the earlier set of routes unreachable through
``reverse()``.
"""

from django.urls import path

from apps.properties import views

app_name = "portfolio"

urlpatterns = [
    # Properties
    path("properties/", views.PropertyListView.as_view(), name="property-list"),
    path("properties/new/", views.PropertyCreateView.as_view(), name="property-create"),
    path("properties/<int:pk>/", views.PropertyDetailView.as_view(), name="property-detail"),
    path(
        "properties/<int:pk>/banner/",
        views.PropertyBannerView.as_view(),
        name="property-banner",
    ),
    path("properties/<int:pk>/edit/", views.PropertyUpdateView.as_view(), name="property-update"),
    path(
        "properties/<int:pk>/toggle-active/",
        views.PropertyToggleActiveView.as_view(),
        name="property-toggle-active",
    ),
    path("properties/<int:pk>/delete/", views.PropertyDeleteView.as_view(), name="property-delete"),
    # Units
    path(
        "business/nnn/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnPeriodListView"]
        ).NnnPeriodListView.as_view(),
        name="nnn-list",
    ),
    path(
        "business/nnn/new/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnPeriodCreateView"]
        ).NnnPeriodCreateView.as_view(),
        name="nnn-create",
    ),
    path(
        "business/nnn/<int:pk>/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnPeriodDetailView"]
        ).NnnPeriodDetailView.as_view(),
        name="nnn-detail",
    ),
    path(
        "business/nnn/<int:pk>/edit/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnPeriodUpdateView"]
        ).NnnPeriodUpdateView.as_view(),
        name="nnn-update",
    ),
    path(
        "business/nnn/<int:pk>/reset/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnPeriodResetView"]
        ).NnnPeriodResetView.as_view(),
        name="nnn-reset",
    ),
    path(
        "business/nnn/<int:pk>/documents/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnSourceDocumentView"]
        ).NnnSourceDocumentView.as_view(),
        name="nnn-attach-document",
    ),
    path(
        "business/nnn/<int:pk>/documents/<int:document_pk>/detach/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnSourceDocumentDetachView"]
        ).NnnSourceDocumentDetachView.as_view(),
        name="nnn-detach-document",
    ),
    path(
        "business/nnn/<int:pk>/carry-forward/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnPeriodCarryForwardView"]
        ).NnnPeriodCarryForwardView.as_view(),
        name="nnn-carry-forward",
    ),
    path(
        "business/nnn/<int:pk>/generate/",
        __import__(
            "apps.properties.nnn_views", fromlist=["NnnPeriodGenerateView"]
        ).NnnPeriodGenerateView.as_view(),
        name="nnn-generate",
    ),
    path("units/", views.UnitListView.as_view(), name="unit-list"),
    path("units/new/", views.UnitCreateView.as_view(), name="unit-create"),
    path("units/<int:pk>/", views.UnitDetailView.as_view(), name="unit-detail"),
    path(
        "properties/<int:property_pk>/units/<int:unit_pk>/popout/",
        views.UnitPopoutView.as_view(),
        name="unit-popout",
    ),
    path("units/<int:pk>/photo/", views.UnitPhotoView.as_view(), name="unit-photo"),
    path("units/<int:pk>/edit/", views.UnitUpdateView.as_view(), name="unit-update"),
    path(
        "units/<int:pk>/toggle-active/",
        views.UnitToggleActiveView.as_view(),
        name="unit-toggle-active",
    ),
    path("units/<int:pk>/delete/", views.UnitDeleteView.as_view(), name="unit-delete"),
]
