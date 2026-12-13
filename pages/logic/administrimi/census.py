from datetime import datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone

from pages.db.administrimi.models import CensusPeriod
from pages.shared.contracts import AdministrimiService


def today():
    return timezone.localdate()


def current_period():
    # periudha qe nuk ka mbaru ende: e hapur tash ose qe fillon ma vone
    return (
        CensusPeriod.objects.filter(closed_at__isnull=True, end_date__gte=today())
        .order_by("start_date")
        .first()
    )


def countdown(period):
    # sa koh mbetet deri ne fillim, ose deri ne fund nese osht e hapur
    if period.is_open():
        # dita e fundit vlen e plote, mbaron ne mesnate
        target_day = period.end_date + timedelta(days=1)
    else:
        target_day = period.start_date
    target = timezone.make_aware(datetime.combine(target_day, time.min))
    seconds = max(int((target - timezone.now()).total_seconds()), 0)
    return {
        "days": seconds // 86400,
        "hours": seconds % 86400 // 3600,
        "minutes": seconds % 3600 // 60,
    }


def day_label(period):
    # "Day 13 of 62" kur osht e hapur, perndryshe sa dite zgjat
    if period.is_open():
        return f"Day {(today() - period.start_date).days + 1} of {period.length_days()}"
    return f"{period.length_days()} days long"


def period_progress(period):
    # sa perqind e kohes ka kalu, per vijen poshte kartes
    if not period.is_open():
        return 0
    passed = (today() - period.start_date).days + 1
    return round(passed * 100 / period.length_days())


# rradhitja dhe filtrat e historise
PERIOD_SORTS = [
    ("newest", "Newest"),
    ("oldest", "Oldest"),
    ("most", "Most people"),
    ("fewest", "Fewest people"),
    ("households", "Most households"),
    ("longest", "Longest"),
]

PERIOD_SHOW = [
    ("all", "All"),
    ("current", "Current"),
    ("ended", "Ended"),
    ("early", "Ended early"),
]


def list_periods(sort="newest", show="all", year_from=None, year_to=None):
    periods = CensusPeriod.objects.all()

    if show == "current":
        periods = periods.filter(closed_at__isnull=True, end_date__gte=today())
    elif show == "ended":
        periods = periods.filter(Q(closed_at__isnull=False) | Q(end_date__lt=today()))
    elif show == "early":
        periods = periods.filter(closed_at__isnull=False)

    if year_from:
        periods = periods.filter(start_date__year__gte=year_from)
    if year_to:
        periods = periods.filter(start_date__year__lte=year_to)

    if sort == "oldest":
        return periods.order_by("start_date")
    if sort == "longest":
        return sorted(periods, key=lambda p: p.length_days(), reverse=True)
    # most, fewest, households rradhiten sipas numrave kur te lidhet me regjistrimin, deri atehere si newest
    return periods.order_by("-start_date")


def period_years():
    # vitet qe kemi, per listen e viteve te filtri
    return sorted({p.start_date.year for p in CensusPeriod.objects.all()})


def check_dates(start, end):
    # kthen tekstin e gabimit, ose bosh nese datat jane mire
    if not start or not end:
        return "Pick both a start and an end date."
    if end < start:
        return "The end date must be after the start date."
    if end < today():
        return "The end date has already passed."
    return ""


def create_period(start, end):
    error = check_dates(start, end)
    if error:
        return error
    if start < today():
        return "The start date cannot be in the past."
    # veq nje periudhe qe nuk ka mbaru ne te njejten koh
    if current_period():
        return "There is already a census period. Change its dates instead."
    CensusPeriod.objects.create(start_date=start, end_date=end)
    return ""


def change_dates(period_id, start, end):
    error = check_dates(start, end)
    if error:
        return error
    changed = CensusPeriod.objects.filter(id=period_id, closed_at__isnull=True).update(
        start_date=start,
        end_date=end,
    )
    if not changed:
        return "This census period has already ended."
    return ""


def start_now(period_id):
    # fillon sot, nese ishte per ma vone
    changed = CensusPeriod.objects.filter(
        id=period_id,
        closed_at__isnull=True,
        start_date__gt=today(),
    ).update(start_date=today())
    return changed > 0


def end_now(period_id):
    # mbaron menjehere, data e mbarimit behet sot
    changed = CensusPeriod.objects.filter(id=period_id, closed_at__isnull=True).update(
        closed_at=timezone.now(),
        end_date=today(),
    )
    return changed > 0


# sherbimi qe ia ofrojme regjistrimit: a mundet qytetari me dergu formen
class CensusPeriodService(AdministrimiService):

    def is_period_open(self):
        period = current_period()
        return period is not None and period.is_open()