"""Reporting and search, mounted under ``/manage/``."""

from django.urls import path

from apps.reports import views

app_name = "reports"

urlpatterns = [
    path("search/", views.SearchView.as_view(), name="search"),
    path("reports/", views.ReportIndexView.as_view(), name="index"),
    path("reports/<slug:slug>/", views.ReportView.as_view(), name="report"),
]
