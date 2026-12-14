from datetime import date

from django.contrib.auth import get_user_model
from django.db.models import Count
from django.utils import timezone

from pages.db.regjistrimi.models import Building, Household, Member
from pages.shared.contracts import RegjistrimiService


# funksionet qe i perdor moduli Administrimi (permes pages/shared/contracts.py)
# ktu veq lexojme, asgje nuk ndryshohet


def user_name(user):
    # emri i plote nese e ka, perndryshe email-i
    full = user.get_full_name() if hasattr(user, "get_full_name") else ""
    return full or user.email


def find_area(south=None, west=None, north=None, east=None):
    # pinat per harten e adminit; pa kufij = krejt pinat
    buildings = Building.objects.select_related("user").annotate(
        members_count=Count("dwelling__household_records__members")
    )
    if None not in (south, west, north, east):
        buildings = buildings.filter(
            latitude__range=(south, north),
            longitude__range=(west, east),
        )

    pins = []
    for b in buildings:
                pins.append({
            "ref": b.reference_number,
            "status": b.status,
            "lat": float(b.latitude),
            "lng": float(b.longitude),
            "address": b.address,
            "municipality": b.municipality,
            "added_by": user_name(b.user),
            "user_id": b.user_id,
            "members": b.members_count,
        })
    return pins


def totals():
    # numrat kryesore, veq nga regjistrimet e derguara (submitted)
    today = timezone.localdate()
    submitted = Building.objects.filter(status=Building.SUBMITTED)
    return {
        "people": Member.objects.filter(household__dwelling__building__status=Building.SUBMITTED).count(),
        "households": Household.objects.filter(dwelling__building__status=Building.SUBMITTED).count(),
        "submitted_today": submitted.filter(submitted_at__date=today).count(),
    }


def people_by_city():
    # sa njerez ne secilen komune, prej me te madhes
    rows = (
        Member.objects.filter(household__dwelling__building__status=Building.SUBMITTED)
        .values("household__dwelling__building__municipality")
        .annotate(people=Count("id"))
        .order_by("-people")
    )
    return [
        {"city": row["household__dwelling__building__municipality"] or "Unknown", "people": row["people"]}
        for row in rows
    ]


# grupmoshat (nga, deri)
AGE_GROUPS = [
    ("0-14", 0, 14),
    ("15-24", 15, 24),
    ("25-44", 25, 44),
    ("45-64", 45, 64),
    ("65+", 65, 200),
]


def age_groups():
    counts = {label: 0 for label, _, _ in AGE_GROUPS}
    today = date.today()
    births = Member.objects.filter(
        household__dwelling__building__status=Building.SUBMITTED
    ).values_list("date_of_birth", flat=True)

    for born in births:
        if not born:
            continue
        age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        for label, low, high in AGE_GROUPS:
            if low <= age <= high:
                counts[label] += 1
                break

    return [{"group": label, "people": counts[label]} for label, _, _ in AGE_GROUPS]


# grupet e stafit qe nuk numerohen si qytetare
STAFF_GROUPS = ["ADMIN", "SUPERVISOR"]


def status_counts():
    # per perdorues (qytetar): derguar / ne proces / pa fillu
    # stafi (admin, supervizor) nuk numerohet edhe nese e ka edhe rolin CITIZEN
    citizens = (
        get_user_model().objects.filter(groups__name="CITIZEN")
        .exclude(groups__name__in=STAFF_GROUPS)
        .distinct()
    )
    submitted = citizens.filter(buildings__status=Building.SUBMITTED).distinct()
    in_progress = citizens.filter(buildings__status=Building.DRAFT).exclude(id__in=submitted).distinct()
    total = citizens.count()
    return {
        "submitted": submitted.count(),
        "in_progress": in_progress.count(),
        "empty": total - submitted.count() - in_progress.count(),
        "total": total,
    }


def household_of(user):
    # per tabin Household te faqja Citizens; None nese nuk ka regjistrim
    building = (
        Building.objects.filter(user=user).order_by("-submitted_at", "-created_at").first()
    )
    if not building:
        return None

    household = Household.objects.filter(dwelling__building=building).first()
    members = []
    if household:
        for m in household.members.all():
            members.append({
                "name": f"{m.first_name} {m.last_name}",
                "sex": m.get_sex_display(),
                "date_of_birth": m.date_of_birth,
                "age": m.age,
                "relation": m.get_relation_display(),
            })

    return {
        "ref": building.reference_number,
        "status": building.status,
        "address": building.address,
        "municipality": building.municipality,
        "submitted_at": building.submitted_at,
        "members": members,
        "visitors": household.visitors.count() if household else 0,
        "members_abroad": household.members_abroad.count() if household else 0,
    }


# klasa qe e plotson kontraten, veq i thirr funksionet me nalt
class RegjistrimiReader(RegjistrimiService):

    def find_area(self, south=None, west=None, north=None, east=None):
        return find_area(south, west, north, east)

    def totals(self):
        return totals()

    def people_by_city(self):
        return people_by_city()

    def age_groups(self):
        return age_groups()

    def status_counts(self):
        return status_counts()

    def household_of(self, user):
        return household_of(user)