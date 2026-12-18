from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone

from pages.db.regjistrimi.models import PropertyDocument
from pages.login.models import PENDING, REJECTED, VERIFIED, IdentityDocument, User
from pages.login.roles import CITIZEN, TEAM_ROLES


def documents_by_kind(building):
    # dokumentet e ngarkuara, sipas llojit: {"certificate": doc, ...}
    return {doc.kind: doc for doc in building.documents.all()}


def documents_complete(building):
    # hapi Documents osht kry: te dhenat jane konfirmu, ka te pakten
    # nje dokument per pronesine edhe nje per vendbanimin
    kinds = set(building.documents.values_list("kind", flat=True))
    return (
        building.details_confirmed_at is not None
        and bool(kinds & set(PropertyDocument.OWNERSHIP_KINDS))
        and bool(kinds & set(PropertyDocument.RESIDENCE_KINDS))
    )


@transaction.atomic
def save_property_documents(building, files):
    # files: {"certificate": file, "water_bill": file, ...}, veq ato qe u zgjodhen tani
    changed = set()
    for kind, file in files.items():
        if not file:
            continue
        # i njejti lloj zevendesohet: fshihet fajlli i vjeter
        for old in PropertyDocument.objects.filter(building=building, kind=kind):
            old.file.delete(save=False)
            old.delete()
        doc = PropertyDocument.objects.create(
            building=building, kind=kind, file=file, original_name=file.name[:255],
        )
        changed.add(doc.category)

    # dokument i ri = kontrollohet prape nga admini
    for category in changed:
        setattr(building, f"{category}_status", PENDING)
        setattr(building, f"{category}_reason", "")
        setattr(building, f"{category}_checked_at", None)
        setattr(building, f"{category}_checked_by", None)

    building.details_confirmed_at = timezone.now()
    building.save()


# ---------------- verifikimi i ID-se (admini) ----------------

def _citizens():
    # veq qytetaret: stafi e ka edhe grupin CITIZEN, prandaj i heqim admin/supervizor
    return (
        User.objects.filter(groups__name=CITIZEN, is_active=True)
        .exclude(groups__name__in=TEAM_ROLES)
        .distinct()
    )


def pending_identities(query=""):
    # qytetaret me foto te ID-se qe s'jane kontrollu, ma i vjetri i pari
    people = _citizens().filter(identity_status=PENDING, identity_documents__isnull=False)
    query = query.strip()
    if query:
        people = people.filter(
            Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email__icontains=query))
    return people.annotate(uploaded=Max("identity_documents__uploaded_at")).order_by("uploaded")


def identity_details(person):
    # fotot (majtas) dhe te dhenat per krahasim (djathtas)
    order = [kind for kind, _ in IdentityDocument.KINDS]
    files = sorted(IdentityDocument.objects.filter(user=person), key=lambda doc: order.index(doc.kind))

    if person.citizenship:
        citizenship = person.citizenship.name
    elif person.citizenship_type == User.KOSOVO:
        citizenship = "Kosovo"
    else:
        citizenship = ""
    rows = [
        ("First name", person.first_name),
        ("Last name", person.last_name),
        ("Parent's name", person.parent_name),
        ("Date of birth", person.date_of_birth.strftime("%d.%m.%Y") if person.date_of_birth else ""),
        ("Place of birth", person.place_of_birth),
        ("Gender", person.get_gender_display() if person.gender else ""),
        ("Personal number", person.personal_id or ""),
        ("Passport number", person.passport_number or ""),
        ("Citizenship", citizenship),
    ]
    return files, [(label, value) for label, value in rows if value]


def verify_identity(person, me, status, reason):
    # admini e aprovon ose e refuzon ID-ne; kthen "" ose tekstin e gabimit
    if person.id == me.id:
        return "You can't check your own ID."
    if status not in (VERIFIED, REJECTED):
        return "Pick approve or reject."
    if status == REJECTED and not reason.strip():
        return "Write the reason for the rejection. The citizen will see it."

    # vendimi i pare fiton: nese tjetri e ka kontrollu, update kthen 0
    changed = _citizens().filter(id=person.id, identity_status=PENDING).update(
        identity_status=status,
        identity_reason=reason.strip() if status == REJECTED else "",
        identity_checked_at=timezone.now(),
        identity_checked_by=me,
    )
    if changed != 1:
        return "This item was already checked."
    return ""

