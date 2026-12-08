from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.utils import timezone

from pages.db.administrimi.models import HelpRequest
from pages.login.roles import ADMIN, TEAM_ROLES, has_any_role

# sa mesazhe lejohen per 1 email ne 1 ore
MAX_PER_HOUR = 3

# filtrat e faqes (vlera, teksti)
WHO_CHOICES = [("", "Everyone"), ("unassigned", "Unassigned"), ("mine", "Mine")]
STATE_CHOICES = [
    ("", "Any"),
    ("open", "Open"),
    ("taken", "In progress"),
    ("escalated", "With supervisor"),
    ("answered", "Answered"),
    ("closed", "Closed"),
    ("spam", "Spam"),
]
TOPIC_CHOICES = [("", "Any")] + HelpRequest.TOPICS


def too_many_requests(email):
    one_hour_ago = timezone.now() - timedelta(hours=1)
    sent = HelpRequest.objects.filter(email__iexact=email, created_at__gte=one_hour_ago).count()
    return sent >= MAX_PER_HOUR


def create_help_request(form, user):
    help_request = form.save(commit=False)
    # nese osht i loguar ruajm edhe kush e ka qu
    if user.is_authenticated:
        help_request.user = user
    help_request.save()
    return help_request


def list_help_requests(me, who="", state="", topic="", query=""):
    help_list = HelpRequest.objects.select_related("user", "assigned_to", "answered_by", "spam_by")

    if who == "mine":
        help_list = help_list.filter(assigned_to=me)
    elif who == "unassigned":
        help_list = help_list.filter(status=HelpRequest.OPEN, assigned_to__isnull=True)

    # open/taken/escalated jan krejt status=open, i ndan kush e ka marr
    if state == "open":
        help_list = help_list.filter(status=HelpRequest.OPEN, assigned_to__isnull=True)
    elif state == "taken":
        help_list = help_list.filter(status=HelpRequest.OPEN, assigned_to__isnull=False, escalated_at__isnull=True)
    elif state == "escalated":
        help_list = help_list.filter(status=HelpRequest.OPEN, escalated_at__isnull=False)
    elif state in [HelpRequest.ANSWERED, HelpRequest.CLOSED, HelpRequest.SPAM]:
        help_list = help_list.filter(status=state)

    if topic in [t[0] for t in HelpRequest.TOPICS]:
        help_list = help_list.filter(topic=topic)

    if query:
        help_list = help_list.filter(
            Q(name__icontains=query) | Q(email__icontains=query) | Q(message__icontains=query)
        )
    return help_list


def get_help(help_id):
    return HelpRequest.objects.select_related("user", "assigned_to", "answered_by", "spam_by").filter(pk=help_id).first()


def count_open_help():
    return HelpRequest.objects.filter(status=HelpRequest.OPEN).count()


def waiting_list():
    # ato qe s'i ka marr kush, ma e vjetra e para
    return HelpRequest.objects.filter(status=HelpRequest.OPEN, assigned_to__isnull=True).order_by("created_at")


def admins_with_load():
    # adminat aktiv + sa t'hapura ka secili, ma i liri i pari
    User = get_user_model()
    return (
        User.objects.filter(groups__name=ADMIN, is_active=True)
        .annotate(open_count=Count("help_taken", filter=Q(help_taken__status=HelpRequest.OPEN), distinct=True))
        .order_by("open_count", "first_name")
    )


# ----- veprimet -----
# qdo veprim osht 1 update me kusht, kshtu nese 2 vet klikojn njekohsisht veq 1 fiton.
# kthen True nese u kry


def _open(help_id):
    return HelpRequest.objects.filter(pk=help_id, status=HelpRequest.OPEN)


def take(help_id, me):
    now = timezone.now()
    return _open(help_id).filter(assigned_to__isnull=True).update(
        assigned_to=me, taken_at=now, updated_at=now) == 1


def give_back(help_id, me):
    return _open(help_id).filter(assigned_to=me).update(
        assigned_to=None, taken_at=None, escalated_at=None, updated_at=timezone.now()) == 1


def mark_answered(help_id, me):
    now = timezone.now()
    return _open(help_id).filter(assigned_to=me).update(
        status=HelpRequest.ANSWERED, answered_by=me, answered_at=now, escalated_at=None, updated_at=now) == 1


def send_to_supervisor(help_id, me):
    now = timezone.now()
    return _open(help_id).filter(assigned_to=me, escalated_at__isnull=True).update(
        escalated_at=now, updated_at=now) == 1


def take_back(help_id, me):
    return _open(help_id).filter(assigned_to=me).update(
        escalated_at=None, updated_at=timezone.now()) == 1


def mark_spam(help_id, me):
    # spam veq kur s'ka llogari, per llogarit osht Flag
    return _open(help_id).filter(assigned_to=me, user__isnull=True).update(
        status=HelpRequest.SPAM, spam_by=me, updated_at=timezone.now()) == 1


def assign(help_id, staff_id):
    # supervizori ia jep dikujt prej ekipit
    if not str(staff_id).isdigit():
        return False
    person = get_user_model().objects.filter(pk=staff_id, is_active=True).first()
    if person is None or not has_any_role(person, TEAM_ROLES):
        return False
    now = timezone.now()
    return _open(help_id).update(assigned_to=person, taken_at=now, escalated_at=None, updated_at=now) == 1


def unassign(help_id):
    return _open(help_id).update(
        assigned_to=None, taken_at=None, escalated_at=None, updated_at=timezone.now()) == 1


def close(help_id):
    return HelpRequest.objects.filter(
        pk=help_id, status__in=[HelpRequest.ANSWERED, HelpRequest.SPAM]
    ).update(status=HelpRequest.CLOSED, updated_at=timezone.now()) == 1


def reopen(help_id):
    return HelpRequest.objects.filter(pk=help_id).exclude(status=HelpRequest.OPEN).update(
        status=HelpRequest.OPEN, answered_by=None, answered_at=None, spam_by=None,
        updated_at=timezone.now()) == 1