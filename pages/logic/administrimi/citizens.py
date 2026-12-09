from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from datetime import timedelta

from django.utils import timezone
from pages.login.models import User
from pages.login.roles import ADMIN, CITIZEN, SUPERVISOR


def search_users(query, role, citizen_type, status, date_from, date_to, sort):
    users = User.objects.prefetch_related("groups")

    # qdo fjale duhet me u gjet diku, kshtu "Alba Rudari" e gjen
    for word in query.split():
        users = users.filter(
            Q(first_name__icontains=word)
            | Q(last_name__icontains=word)
            | Q(email__icontains=word)
            | Q(personal_id__icontains=word)
            | Q(passport_number__icontains=word)
            | Q(phone_number__icontains=word)
        )

    if role in [ADMIN, SUPERVISOR, CITIZEN]:
        users = users.filter(groups__name=role).distinct()

    if citizen_type == User.KOSOVO or citizen_type == User.FOREIGN:
        users = users.filter(citizenship_type=citizen_type)

    if status == "active":
        users = users.filter(is_active=True)
    if status == "deactivated":
        users = users.filter(is_active=False)

    # datat vijn si "2026-12-07", nese jan gabim parse_date kthen None
    start = parse_date(date_from) if date_from else None
    end = parse_date(date_to) if date_to else None
    if start:
        users = users.filter(date_joined__date__gte=start)
    if end:
        users = users.filter(date_joined__date__lte=end)

    # renditja
    if sort == "oldest":
        users = users.order_by("date_joined")
    elif sort == "az":
        users = users.order_by("last_name", "first_name")
    elif sort == "za":
        users = users.order_by("-last_name", "-first_name")
    else:
        users = users.order_by("-date_joined")

    return users


def get_user(user_id):
    return get_object_or_404(User.objects.prefetch_related("groups"), pk=user_id)


def count_citizens():
    # veq qytetaret, njejt si te home page
    return User.objects.filter(groups__name=CITIZEN).count()


# zgjedhjet e filtrave (vlera, teksti n'faqe)
SORTS = [
    ("newest", "Newest first"),
    ("oldest", "Oldest first"),
    ("az", "Surname A to Z"),
    ("za", "Surname Z to A"),
]
ROLE_CHOICES = [("", "Any"), (CITIZEN, "Citizens"), (ADMIN, "Admins"), (SUPERVISOR, "Supervisors")]
TYPE_CHOICES = [("", "Any"), (User.KOSOVO, "Kosovo"), (User.FOREIGN, "Foreign")]
STATUS_CHOICES = [("", "Any"), ("active", "Active"), ("deactivated", "Deactivated")]


def citizen_stats():
    # numrat per kartat nalt
    week_ago = timezone.now() - timedelta(days=7)
    return {
        "accounts": User.objects.count(),
        "new_week": User.objects.filter(date_joined__gte=week_ago).count(),
        "kosovo": User.objects.filter(citizenship_type=User.KOSOVO).count(),
        "foreign": User.objects.filter(citizenship_type=User.FOREIGN).count(),
        "active": User.objects.filter(is_active=True).count(),
        "deactivated": User.objects.filter(is_active=False).count(),
    }
