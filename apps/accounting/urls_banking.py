"""The primary Banking destination, mounted at ``/manage/banking/``."""

from django.urls import path

from .views import BankingView

app_name = "banking"

urlpatterns = [
    path("", BankingView.as_view(), name="index"),
]
