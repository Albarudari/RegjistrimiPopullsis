from django.contrib.auth import get_user_model
from django.utils import timezone

from pages.db.administrimi.models import Flag

FLAG_REASONS = Flag.REASONS
FLAG_OUTCOMES = Flag.OUTCOMES

# filtrat e faqes Flagged
SHOW_CHOICES = [
    ("waiting", "Waiting"),
    ("cleared", "Cleared"),
    ("action", "Action taken"),
    ("all", "All"),
]
REASON_FILTERS = [("all", "All")] + Flag.REASONS


def create_flag(account_id, me, reason, description, source, help_request=None):
    # kthen tekstin e gabimit, ose bosh nese u ruajt
    if reason not in dict(Flag.REASONS):
        return "Pick a reason."
    if not description.strip():
        return "Describe the problem so a supervisor knows what to check."
    account = get_user_model().objects.filter(id=account_id).first()
    if account is None:
        return "This account does not exist."
    if account.id == me.id:
        return "You cannot flag your own account."
    # nje flag i hapur per llogari mjafton
    if Flag.objects.filter(account=account, resolved_at__isnull=True).exists():
        return "This account is already waiting for a supervisor."
    Flag.objects.create(
        account=account,
        flagged_by=me,
        reason=reason,
        description=description.strip()[:3000],
        source=source,
        help_request=help_request,
    )
    return ""


def waiting_account_ids():
    # llogarite me flag te hapur, per chipin Flagged te Citizens
    return set(Flag.objects.filter(resolved_at__isnull=True).values_list("account_id", flat=True))


def count_waiting():
    return Flag.objects.filter(resolved_at__isnull=True).count()


def flag_counts():
    total = Flag.objects.count()
    waiting = count_waiting()
    return {"waiting": waiting, "resolved": total - waiting, "total": total}


def list_flags(show="waiting", reason="all"):
    flags = Flag.objects.select_related("account", "flagged_by", "resolved_by")
    if show == "waiting":
        flags = flags.filter(resolved_at__isnull=True)
    elif show == "cleared":
        flags = flags.filter(outcome="none")
    elif show == "action":
        flags = flags.filter(resolved_at__isnull=False).exclude(outcome="none")
    if reason != "all":
        flags = flags.filter(reason=reason)
    return flags


def get_flag(flag_id):
    return Flag.objects.select_related("account", "flagged_by", "resolved_by").filter(id=flag_id).first()


def earlier_flags(flag):
    # sa flaga ka pas kjo llogari para ketij
    return Flag.objects.filter(account_id=flag.account_id, created_at__lt=flag.created_at).count()


def resolve_flag(flag_id, me, outcome, report):
    # mbyllet veq nese osht ende i hapur, njejt si te help requests
    if outcome not in dict(Flag.OUTCOMES):
        return "Pick an outcome."
    if not report.strip():
        return "Write what you did before resolving the flag."
    changed = Flag.objects.filter(id=flag_id, resolved_at__isnull=True).update(
        resolved_by=me,
        resolved_at=timezone.now(),
        outcome=outcome,
        report=report.strip()[:3000],
    )
    if not changed:
        return "This flag was already resolved."
    return ""