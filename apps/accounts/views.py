"""Phase 1 views: sign-in, account self-service, and account administration.

Authorization lives here, not in templates: every view that returns RHP data is
gated by a mixin from :mod:`apps.accounts.permissions` (ADR-003).
"""

import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views import View
from django.views.generic import DetailView, FormView, ListView, TemplateView

from apps.accounts import emails
from apps.accounts.forms import (
    AccountPhotoForm,
    InvitationPasswordForm,
    ProfileForm,
    TenantCreateForm,
    TenantRoleForm,
    ThrottledLoginForm,
)
from apps.accounts.models import Role, TenantProfile, User
from apps.accounts.permissions import (
    AdminRequiredMixin,
    ManagerRequiredMixin,
    StaffRequiredMixin,
)
from apps.accounts.throttle import LoginThrottle, client_ip
from apps.accounts.tokens import invitation_token_generator
from apps.audit.models import AuditAction
from apps.common.workspaces import section_navigation, selected_staff_workspace
from apps.leases import services as lease_services
from apps.leases.models import Lease, LeaseStatus
from apps.leases.views import visible_lease_for as leases_visible_for
from apps.ledger import services as ledger_services
from apps.properties.models import Property, Unit

logger = logging.getLogger("apps.accounts")


def photo_response(field_file) -> FileResponse:
    """Serve a stored photo from the application, never from the proxy.

    ``private`` keeps it out of shared caches; ``nosniff`` stops a browser
    treating one file type as another (docs/security.md).
    """
    field_file.open("rb")
    response = FileResponse(field_file)
    response["Cache-Control"] = "private, max-age=300"
    response["X-Content-Type-Options"] = "nosniff"
    return response


# --- Authentication -------------------------------------------------------


class ThrottledLoginView(LoginView):
    """Sign-in with a failure budget; see docs/security.md for the thresholds."""

    template_name = "account/login.html"
    form_class = ThrottledLoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        username = form.cleaned_data.get("username", "")
        LoginThrottle().record_success(username, client_ip(self.request))
        logger.info("login success user=%s", form.get_user().pk)
        return super().form_valid(form)

    def form_invalid(self, form):
        # A throttled attempt is not another credential failure: recording it
        # would extend the lockout every time the user retries.
        if not ThrottledLoginForm.is_throttle_error(form):
            username = self.request.POST.get("username", "")
            LoginThrottle().record_failure(username, client_ip(self.request))
            logger.warning("login failure username=%r", username[:150])
        return super().form_invalid(form)


class TenantDashboardView(LoginRequiredMixin, View):
    """The tenant's home: their five questions answered on one page.

    This is also the role-aware landing (`LOGIN_REDIRECT_URL`), so a tenant who
    signs in arrives here. Staff are sent to the management area instead, which is
    friendlier than a 403 on the page they were redirected to.

    Everything shown is derived: the balance and the activity come from
    `apps.ledger.services.build_ledger`, the same definition the staff ledger
    reads, and the lease comes from `Lease.objects.visible_for` — so a tenant can
    only ever see their own tenancy. Maintenance reads explicitly shared history,
    independently of the currently displayed lease; announcements belong to Phase 8.
    """

    template_name = "account/dashboard.html"

    def get(self, request):
        if request.user.is_rhp_staff:
            return redirect("manage:home")

        lease_services.activate_due_leases(actor=request.user)
        lease = leases_visible_for(request.user)
        ledger = ledger_services.build_ledger(lease) if lease else None
        from apps.communications.summary import communications_summary
        from apps.insurance.services import state_for as insurance_state_for
        from apps.maintenance.summary import maintenance_summary

        communications = communications_summary(request.user)
        insurance_state = insurance_state_for(lease) if lease else None
        days_remaining = _days_remaining(lease)
        next_steps = []
        if insurance_state in ("MISSING", "REJECTED"):
            next_steps.append(
                {
                    "label": "Supply renters insurance proof",
                    "detail": "Your lease requires proof. Upload it so the manager can review it.",
                    "url": reverse("tenant_insurance:insurance"),
                    "action": "Open insurance",
                }
            )
        if communications and communications["unread"]:
            next_steps.append(
                {
                    "label": "Read your messages",
                    "detail": f"You have {communications['unread']} unread conversation"
                    f"{'' if communications['unread'] == 1 else 's'} from RHP.",
                    "url": reverse("tenant_communications:index"),
                    "action": "Open messages",
                }
            )
        if ledger and ledger.due_now > 0:
            next_steps.append(
                {
                    "label": "Payment due now",
                    "detail": f"{ledger.due_now} is due now; see your statement for the details.",
                    "url": reverse("payments:home"),
                    "action": "View payments",
                }
            )
        if days_remaining is not None and 0 <= days_remaining <= 30:
            next_steps.append(
                {
                    "label": "Your lease ends soon",
                    "detail": f"Your current term ends in {days_remaining} day"
                    f"{'' if days_remaining == 1 else 's'}.",
                    "url": reverse("tenancy:lease"),
                    "action": "View lease",
                }
            )
        return render(
            request,
            self.template_name,
            {
                "lease": lease,
                "ledger": ledger,
                "activity_limit": settings.RHP_LEDGER_ACTIVITY_LIMIT,
                "lease_days_remaining": days_remaining,
                "maintenance": maintenance_summary(request.user),
                "communications": communications,
                "insurance_lease": lease,
                "insurance_state": insurance_state,
                "next_steps": next_steps,
            },
        )


def _days_remaining(lease):
    """Days until a lease ends: positive while it runs, negative once it has."""
    if lease is None:
        return None
    return (lease.end_date - timezone.localdate()).days


# --- Account self-service -------------------------------------------------


class ProfileView(LoginRequiredMixin, View):
    """Tenants edit their contact details; staff see a read-only summary."""

    template_name = "account/profile.html"

    def get(self, request):
        profile = getattr(request.user, "tenant_profile", None)
        form = ProfileForm(instance=profile) if request.user.is_tenant else None
        return render(
            request,
            self.template_name,
            {
                "form": form,
                "profile": profile,
                "photo_form": AccountPhotoForm(instance=request.user),
            },
        )

    def post(self, request):
        if not request.user.is_tenant:
            raise PermissionDenied("Staff accounts do not hold tenant contact details.")
        profile, _ = TenantProfile.objects.get_or_create(user=request.user)
        form = ProfileForm(request.POST, instance=profile)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form, "profile": profile})
        form.save()
        logger.info("profile updated user=%s", request.user.pk)
        messages.success(request, "Your contact details were updated.")
        return redirect("accounts:profile")


class WorkspaceSwitchView(StaffRequiredMixin, View):
    """Switch the owner between the Business and Operations shells.

    The choice is a session preference, not the saved landing page: opening a
    property or tenant does not silently rename the navigation.
    """

    http_method_names = ["post"]

    def post(self, request, workspace):
        from apps.common.workspaces import set_staff_workspace

        if not request.user.is_superuser:
            raise PermissionDenied("Only the owner account has a workspace switch.")
        if workspace not in ("business", "operations"):
            raise Http404
        set_staff_workspace(request, workspace)
        return redirect("manage:home")


class LandingPreferenceView(StaffRequiredMixin, View):
    """Store where this staff account starts; business is the owner's workspace."""

    def post(self, request):
        from apps.accounts.models import LandingWorkspace

        workspace = request.POST.get("workspace", "")
        if workspace not in LandingWorkspace.values:
            raise PermissionDenied("Unknown landing page.")
        if workspace == LandingWorkspace.BUSINESS and not request.user.is_superuser:
            raise PermissionDenied("Only the owner account may land on the business overview.")
        request.user.landing_workspace = workspace
        request.user.save(update_fields=["landing_workspace"])
        from apps.common.workspaces import set_staff_workspace

        set_staff_workspace(request, workspace.lower())
        messages.success(request, "Your landing page was updated.")
        return redirect("manage:home")


class InvitationAcceptView(FormView):
    """Accept a tenant invitation: verify the token, set a password, sign in."""

    template_name = "account/invite.html"
    form_class = InvitationPasswordForm

    def dispatch(self, request, uidb64, token, *args, **kwargs):
        self.invited_user = self._resolve_user(uidb64)
        if self.invited_user is None or not invitation_token_generator.check_token(
            self.invited_user, token
        ):
            return render(request, "account/invite_invalid.html", status=400)
        return super().dispatch(request, *args, **kwargs)

    @staticmethod
    def _resolve_user(uidb64: str) -> User | None:
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            return User.objects.get(pk=uid)
        except TypeError, ValueError, OverflowError, User.DoesNotExist:
            return None

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.invited_user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["invited_user"] = self.invited_user
        return context

    def form_valid(self, form):
        user = form.save()
        login(self.request, user, backend="django.contrib.auth.backends.ModelBackend")
        logger.info("invitation accepted user=%s", user.pk)
        messages.success(self.request, "Your password is set. Welcome to RHP.")
        return redirect("accounts:home")


# --- Management area: accounts --------------------------------------------


def _invited_accounts():
    """Accounts that were created but have never set a password.

    Django stores an unusable password with a leading ``!`` and has no queryset
    filter for it, so the prefix is used directly (asserted by tests).
    """
    return User.objects.filter(password__startswith="!")  # noqa: S106 - unusable-password prefix


class ManageHomeView(StaffRequiredMixin, TemplateView):
    """Staff landing page, with the counters each role can actually use.

    The portfolio counts come from `apps.properties`. This view aggregates
    another app's public models because it *is* the cross-domain landing page;
    Phase 9 moves dashboards into their own app.
    """

    template_name = "management/home.html"

    def get(self, request, *args, **kwargs):
        requested = request.GET.get("workspace")
        if (
            request.user.is_superuser
            and requested in ("business", "operations")
            and requested != selected_staff_workspace(request)
        ):
            from apps.common.workspaces import set_staff_workspace

            set_staff_workspace(request, requested)
            return redirect("manage:home")
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        lease_services.activate_due_leases(actor=self.request.user)
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["is_admin"] = user.is_admin_or_above
        context["is_manager"] = user.is_manager_or_above
        from apps.maintenance.summary import maintenance_summary

        context["maintenance"] = maintenance_summary(user)
        from apps.communications.summary import communications_summary

        context["communications"] = communications_summary(user)

        if user.is_manager_or_above:
            from apps.dashboard import activity
            from apps.dashboard import services as dashboard_services

            context["dashboard"] = dashboard_services.project(user)
            from apps.dashboard import workspaces as dashboard_workspaces

            workspace = selected_staff_workspace(self.request)
            context["workspace"] = workspace
            context["landing_workspace"] = user.landing_workspace
            context["business"] = (
                dashboard_workspaces.business_overview(user) if workspace == "business" else None
            )
            context["today"] = (
                dashboard_workspaces.operations_today(user) if workspace == "operations" else None
            )
            context["property_active_count"] = Property.objects.active().count()
            context["property_total_count"] = Property.objects.count()
            context["unit_active_count"] = Unit.objects.active().count()
            context["unit_total_count"] = Unit.objects.count()
            context["tenant_active_count"] = User.objects.filter(
                role=Role.TENANT, is_active=True
            ).count()

            # Occupancy comes from the lease definition, never from a stored flag:
            # a unit is occupied while an active lease's term covers today.
            occupied_unit_ids = Lease.objects.current().values("unit_id")
            in_service = Unit.objects.active()
            context["unit_occupied_count"] = in_service.filter(pk__in=occupied_unit_ids).count()
            context["unit_vacant_count"] = in_service.exclude(pk__in=occupied_unit_ids).count()
            context["lease_active_count"] = Lease.objects.active().count()
            context["lease_draft_count"] = Lease.objects.filter(status=LeaseStatus.DRAFT).count()
            context["lease_expiring_count"] = Lease.objects.expiring_within(30).count()

            # Money comes from the ledger's own definitions, not from a second
            # opinion about what a balance is (ADR-008).
            metrics = context["dashboard"]["metrics"]
            context["ledger_outstanding"] = metrics["balances"].value
            context["ledger_due_now"] = metrics["due-now"].value
            context["ledger_arrears"] = metrics["past-due"].value
            context["ledger_arrears_leases"] = metrics["overdue-accounts"].value

        if user.is_manager_or_above:
            context["tenant_invited_count"] = _invited_accounts().filter(role=Role.TENANT).count()
            setup_steps = [
                (
                    "Add a property",
                    context["property_total_count"] > 0,
                    reverse("portfolio:property-create"),
                ),
                (
                    "Add a unit",
                    context["unit_total_count"] > 0,
                    reverse("portfolio:unit-create"),
                ),
                (
                    "Add a tenant",
                    context["tenant_active_count"] > 0,
                    reverse("manage:account-create"),
                ),
                (
                    "Create or activate a lease",
                    context["lease_active_count"] > 0,
                    reverse("leases:lease-create"),
                ),
            ]
            context["setup_checklist"] = [
                {"label": label, "done": done, "url": url, "action": "Review" if done else "Add"}
                for label, done, url in setup_steps
            ]
            context["setup_complete_count"] = sum(done for _, done, _ in setup_steps)
            context["recent_events"] = activity.project(
                activity.visible(user).exclude(action=AuditAction.ROLE_CHANGED)[:10]
            )
        return context


class TenantAccountListView(ManagerRequiredMixin, ListView):
    """Tenant accounts are operational work for managers and administrators."""

    template_name = "management/account_list.html"
    context_object_name = "accounts"
    paginate_by = 25

    def get_queryset(self):
        queryset = (
            User.objects.filter(role=Role.TENANT)
            .select_related("tenant_profile")
            .order_by("last_name", "first_name", "username")
        )
        search = self.request.GET.get("q", "").strip()
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
            )
        status = self.request.GET.get("status", "")
        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)
        elif status == "invited":
            queryset = _invited_accounts().filter(role=Role.TENANT)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search"] = self.request.GET.get("q", "")
        context["status"] = self.request.GET.get("status", "")
        return context


class TenantAccountCreateView(ManagerRequiredMixin, FormView):
    """Admin-created tenant accounts: staff stays in control of who gets access."""

    template_name = "management/account_form.html"
    form_class = TenantCreateForm

    def form_valid(self, form):
        from django.db import transaction

        from apps.contacts.services import person_for_user

        with transaction.atomic():
            user = User.objects.create_user(
                username=form.cleaned_data["username"],
                email=form.cleaned_data["email"],
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data["last_name"],
                role=Role.TENANT,
            )
            TenantProfile.objects.create(user=user, phone=form.cleaned_data["phone"])
            # The party record is created with its optional login, so the person can be
            # put on a lease immediately (ADR-029 D2).
            person_for_user(user, phone=form.cleaned_data["phone"])
        delivered = emails.send_invitation(user, self.request.build_absolute_uri("/"))
        logger.info(
            "tenant account created user=%s by=%s emailed=%s",
            user.pk,
            self.request.user.pk,
            delivered,
        )
        if delivered:
            messages.success(self.request, f"Invitation sent to {user.email}.")
        else:
            messages.warning(
                self.request,
                "Account created, but the invitation email was not sent. "
                "Ask the site administrator to check email delivery.",
            )
        return redirect("manage:account-detail", pk=user.pk)


class TenantAccountDetailView(ManagerRequiredMixin, DetailView):
    template_name = "management/account_detail.html"
    context_object_name = "account"

    def get_queryset(self):
        return User.objects.select_related("tenant_profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["role_form"] = TenantRoleForm(instance=self.object)
        context["can_change_roles"] = self.request.user.is_superadmin
        profile = getattr(self.object, "tenant_profile", None)
        context["profile"] = profile
        context["photo_form"] = AccountPhotoForm(instance=self.object)
        context["can_manage_photo"] = (
            self.request.user.is_admin_or_above or self.request.user.pk == self.object.pk
        )
        sections = (
            ("overview", "Overview"),
            ("tenancies", "Tenancies"),
            ("contact", "Contact & photo"),
            ("access", "Account & access"),
        )
        section = self.request.GET.get("section", "overview")
        if section not in dict(sections):
            section = "overview"
        leases = list(
            Lease.objects.filter(lease_tenants__tenant=self.object)
            .select_related("unit__property")
            .prefetch_related("lease_tenants__person", "lease_tenants__tenant")
            .distinct()
            .order_by("-start_date", "-pk")
        )
        current_ids = set(
            Lease.objects.current()
            .filter(pk__in=[lease.pk for lease in leases])
            .values_list("pk", flat=True)
        )
        context.update(
            account_section=section,
            record_tabs=section_navigation(self.request.path, sections, section),
            current_tenancies=[lease for lease in leases if lease.pk in current_ids],
            other_tenancies=[lease for lease in leases if lease.pk not in current_ids],
        )
        return context


class AccountPhotoUpdateView(AdminRequiredMixin, View):
    """Set, replace, or remove any account's photo.

    Administrators may edit any account. Managers and tenants change their own
    photo through Profile & account, not this management route.
    """

    http_method_names = ["post"]

    def post(self, request, pk):
        account = get_object_or_404(User, pk=pk)
        previous = account.photo.name if account.photo else ""
        form = AccountPhotoForm(request.POST, request.FILES, instance=account)

        if not form.is_valid():
            for error in form.errors.get("photo", []):
                messages.error(request, error)
            for error in form.errors.get("remove_photo", []):
                messages.error(request, error)
            return redirect(
                reverse("manage:account-detail", args=[account.pk]) + "?section=contact"
            )

        account = form.save()
        current = account.photo.name if account.photo else ""
        if previous and previous != current:
            account.photo.storage.delete(previous)

        logger.info("account photo updated user=%s has_photo=%s", account.pk, bool(current))
        messages.success(
            request,
            f"{account.display_name}'s photo was removed."
            if not current
            else f"{account.display_name}'s photo was updated.",
        )
        return redirect(reverse("manage:account-detail", args=[account.pk]) + "?section=contact")


class AccountPhotoView(ManagerRequiredMixin, View):
    """Serve an account photo through the application, never from /media."""

    http_method_names = ["get"]

    def get(self, request, pk):
        account = get_object_or_404(User, pk=pk)
        if not account.photo:
            raise Http404("This account has no photo.")
        return photo_response(account.photo)


class OwnPhotoUpdateView(LoginRequiredMixin, View):
    """The signed-in user's own photo. The account is implied by the session."""

    http_method_names = ["post"]

    def post(self, request):
        previous = request.user.photo.name if request.user.photo else ""
        form = AccountPhotoForm(request.POST, request.FILES, instance=request.user)
        if not form.is_valid():
            for error in form.errors.get("photo", []):
                messages.error(request, error)
            for error in form.errors.get("remove_photo", []):
                messages.error(request, error)
            return redirect("accounts:profile")
        user = form.save()
        current = user.photo.name if user.photo else ""
        if previous and previous != current:
            user.photo.storage.delete(previous)
        logger.info("own photo updated user=%s has_photo=%s", user.pk, bool(current))
        messages.success(
            request,
            "Your photo was updated." if current else "Your photo was removed.",
        )
        return redirect("accounts:profile")


class OwnPhotoView(LoginRequiredMixin, View):
    """A user's own photo, served by session identity rather than a URL id."""

    http_method_names = ["get"]

    def get(self, request):
        if not request.user.photo:
            raise Http404("There is no photo on your account.")
        return photo_response(request.user.photo)


class TenantAccountToggleActiveView(ManagerRequiredMixin, View):
    """Deactivate or reactivate. Accounts are never deleted."""

    http_method_names = ["post"]

    def post(self, request, pk):
        account = get_object_or_404(User, pk=pk, role=Role.TENANT)
        account.is_active = not account.is_active
        account.save(update_fields=["is_active"])
        logger.info(
            "account active=%s user=%s by=%s", account.is_active, account.pk, request.user.pk
        )
        state = "reactivated" if account.is_active else "deactivated"
        messages.success(request, f"{account.display_name} was {state}.")
        return redirect(reverse("manage:account-detail", args=[account.pk]) + "?section=access")


class TenantAccountResendInviteView(ManagerRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        account = get_object_or_404(User, pk=pk, role=Role.TENANT)
        if account.has_usable_password():
            messages.warning(
                request,
                f"{account.display_name} has already set a password; "
                "send a password reset instead.",
            )
            return redirect(reverse("manage:account-detail", args=[account.pk]) + "?section=access")
        delivered = emails.send_invitation(account, request.build_absolute_uri("/"))
        if delivered:
            messages.success(request, f"Invitation re-sent to {account.email}.")
        else:
            messages.warning(
                request,
                "The invitation email was not sent. "
                "Ask the site administrator to check email delivery.",
            )
        return redirect(reverse("manage:account-detail", args=[account.pk]) + "?section=access")


class TenantRoleChangeView(AdminRequiredMixin, View):
    """Role changes are privileged: only a superadmin may perform them."""

    http_method_names = ["post"]

    def post(self, request, pk):
        if not request.user.is_superadmin:
            raise PermissionDenied("Only a superadmin may change roles.")
        account = get_object_or_404(User, pk=pk)
        # Captured before the form is bound: a ModelForm mutates its instance
        # during validation, so reading it afterward would report the new role.
        previous = account.role
        form = TenantRoleForm(request.POST, instance=account)
        if not form.is_valid():
            messages.error(request, "That role change was not valid.")
            return redirect(reverse("manage:account-detail", args=[account.pk]) + "?section=access")
        account = form.save()
        logger.info(
            "role changed user=%s from=%s to=%s by=%s",
            account.pk,
            previous,
            account.role,
            request.user.pk,
        )
        messages.success(request, f"{account.display_name} is now {account.get_role_display()}.")
        return redirect(reverse("manage:account-detail", args=[account.pk]) + "?section=access")
