from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Count
from django.utils import timezone

from pages.db.administrimi.models import ChangeLog, Flag, HelpRequest
from pages.login.roles import ADMIN, CITIZEN, SUPERVISOR, has_role, is_main_supervisor

from .flags import count_waiting
from .help import count_open_help

User = get_user_model()


def role_label(person):
    if person.is_superuser and has_role(person, SUPERVISOR):
        return "Main supervisor"
    if has_role(person, SUPERVISOR):
        return "Supervisor"
    if has_role(person, ADMIN):
        return "Admin"
    return "Citizen"


def staff_list():
    # krejt ekipi, me sa kerkesa edhe flaga i ka kry secili
    people = (
        User.objects.filter(groups__name__in=[ADMIN, SUPERVISOR])
        .distinct()
        .annotate(
            answered=Count("help_answered", distinct=True),
            resolved=Count("flags_resolved", distinct=True),
        )
        .prefetch_related("groups")
    )
    rows = []
    for person in people:
        names = {g.name for g in person.groups.all()}
        if person.is_superuser and SUPERVISOR in names:
            role = "main"
        elif SUPERVISOR in names:
            role = "supervisor"
        else:
            role = "admin"
        rows.append({"person": person, "role": role})
    # supervizori kryesor, supervizoret, pastaj adminat
    order = {"main": 0, "supervisor": 1, "admin": 2}
    rows.sort(key=lambda r: (order[r["role"]], r["person"].get_full_name()))
    return rows


def staff_stats():
    week = timezone.now() - timedelta(days=7)
    return {
        "admins": User.objects.filter(groups__name=ADMIN).exclude(groups__name=SUPERVISOR).count(),
        "supervisors": User.objects.filter(groups__name=SUPERVISOR).count(),
        "help_week": HelpRequest.objects.filter(answered_at__gte=week).count(),
        "flags_week": Flag.objects.filter(resolved_at__gte=week).count(),
        "help_open": count_open_help(),
        "flags_open": count_waiting(),
    }


def staff_log():
    return ChangeLog.objects.filter(kind=ChangeLog.ROLE).select_related("account", "changed_by")[:20]


def find_account(text):
    # me numer personal ose me email
    text = (text or "").strip()
    if text.isdigit():
        return User.objects.filter(personal_id=text).first()
    if "@" in text:
        return User.objects.filter(email__iexact=text).first()
    return None


def set_role(person, me, role):
    # kthen tekstin e gabimit, ose bosh nese u ndryshua
    if role not in ["admin", "supervisor", "citizen"]:
        return "Pick a role."
    if person.id == me.id:
        return "You cannot change your own role."
    if person.is_superuser:
        return "The main supervisor is protected."
    if (role == "supervisor" or has_role(person, SUPERVISOR)) and not is_main_supervisor(me):
        return "Only the main supervisor can give or remove the Supervisor role."
    if not person.is_active:
        return "This account is deactivated."

    before = role_label(person)
    admin_group = Group.objects.get(name=ADMIN)
    supervisor_group = Group.objects.get(name=SUPERVISOR)
    # roli i qytetarit mbetet gjithmone
    person.groups.add(Group.objects.get(name=CITIZEN))
    person.groups.remove(admin_group, supervisor_group)
    if role == "admin":
        person.groups.add(admin_group)
    elif role == "supervisor":
        person.groups.add(supervisor_group)

    after = role_label(person)
    if before != after:
        ChangeLog.objects.create(account=person, changed_by=me, kind=ChangeLog.ROLE,
                                 field="Role", before=before, after=after)
    return ""