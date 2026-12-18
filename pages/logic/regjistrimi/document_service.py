from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone

from pages.db.regjistrimi.models import Building, Household, PropertyDocument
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


# ---------------- verifikimi i dokumenteve (admini) ----------------

# llojet qe kontrollohen ne faqen Verification
IDENTITY = "identity"
GROUPS = [PropertyDocument.OWNERSHIP, PropertyDocument.RESIDENCE]
KINDS = [IDENTITY] + GROUPS
KIND_LABELS = {IDENTITY: "ID", PropertyDocument.OWNERSHIP: "Ownership", PropertyDocument.RESIDENCE: "Residence"}


def _citizens():
    # veq qytetaret: stafi e ka edhe grupin CITIZEN, prandaj i heqim admin/supervizor
    return (
        User.objects.filter(groups__name=CITIZEN, is_active=True)
        .exclude(groups__name__in=TEAM_ROLES)
        .distinct()
    )


def _group_kinds(group):
    return PropertyDocument.OWNERSHIP_KINDS if group == PropertyDocument.OWNERSHIP else PropertyDocument.RESIDENCE_KINDS


def _check_decision(status, reason):
    # vendimi duhet me qene verified ose rejected, refuzimi gjithmone me arsye
    if status not in (VERIFIED, REJECTED):
        return "Pick approve or reject."
    if status == REJECTED and not reason.strip():
        return "Write the reason for the rejection. The citizen will see it."
    return ""


def verify_identity(person, me, status, reason, only_if_pending=True):
    # admini e aprovon ose e refuzon ID-ne; kthen "" ose tekstin e gabimit
    # only_if_pending=False: supervizori e korrigjon nje vendim te vjeter
    if person.id == me.id:
        return "You can't check your own ID."
    error = _check_decision(status, reason)
    if error:
        return error

    rows = _citizens().filter(id=person.id)
    if only_if_pending:
        # vendimi i pare fiton: nese tjetri e ka kontrollu, update kthen 0
        rows = rows.filter(identity_status=PENDING)
    else:
        # korrigjimi: veq ato qe jane kontrollu ma heret
        rows = rows.exclude(identity_status=PENDING)

    changed = rows.update(
        identity_status=status,
        identity_reason=reason.strip() if status == REJECTED else "",
        identity_checked_at=timezone.now(),
        identity_checked_by=me,
    )
    if changed != 1:
        return "This item was already checked."
    return ""


def verify_property(building_id, group, status, reason, me, only_if_pending=True):
    # group = ownership ose residence; e njejta logjike si te ID-ja
    # only_if_pending=False: supervizori e korrigjon nje vendim te vjeter
    if group not in GROUPS:
        return "Unknown document group."
    if Building.objects.filter(id=building_id, user=me).exists():
        return "You can't check your own documents."
    error = _check_decision(status, reason)
    if error:
        return error

    rows = Building.objects.filter(id=building_id)
    if only_if_pending:
        # vendimi i pare fiton: nese tjetri e ka kontrollu, update kthen 0
        rows = rows.filter(**{f"{group}_status": PENDING})
    else:
        # korrigjimi: veq ato qe jane kontrollu ma heret
        rows = rows.exclude(**{f"{group}_status": PENDING})

    changed = rows.update(**{
        f"{group}_status": status,
        f"{group}_reason": reason.strip() if status == REJECTED else "",
        f"{group}_checked_at": timezone.now(),
        f"{group}_checked_by": me,
    })
    if changed != 1:
        return "This item was already checked."
    return ""


def _identity_items(query, me, checked=False):
    people = _citizens().filter(identity_documents__isnull=False).exclude(id=me.id)
    if checked:
        people = people.exclude(identity_status=PENDING)
    else:
        people = people.filter(identity_status=PENDING)
    if query:
        people = people.filter(
            Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email__icontains=query))
    people = people.annotate(uploaded=Max("identity_documents__uploaded_at")).select_related("identity_checked_by")
    return [{
        "key": f"{IDENTITY}-{person.id}",
        "kind": IDENTITY,
        "id": person.id,
        "title": person.get_full_name() or person.email,
        "subtitle": "Passport" if person.citizenship_type == User.FOREIGN else "ID card",
        "uploaded": person.uploaded,
        "status": person.identity_status,
        "reason": person.identity_reason,
        "checked_at": person.identity_checked_at,
        "checked_by": person.identity_checked_by,
        "person": person,
    } for person in people]


def _property_items(group, query, me, checked=False):
    # veq objektet qe kane te pakten nje dokument te ketij grupi; jo objektet e veta
    buildings = Building.objects.filter(documents__kind__in=_group_kinds(group)).exclude(user=me)
    if checked:
        buildings = buildings.exclude(**{f"{group}_status": PENDING})
    else:
        buildings = buildings.filter(**{f"{group}_status": PENDING})
    if query:
        buildings = buildings.filter(
            Q(reference_number__icontains=query) | Q(address__icontains=query)
            | Q(user__first_name__icontains=query) | Q(user__last_name__icontains=query))
    buildings = buildings.annotate(uploaded=Max("documents__uploaded_at")).select_related("user", f"{group}_checked_by")
    return [{
        "key": f"{group}-{building.id}",
        "kind": group,
        "id": building.id,
        "title": building.reference_number,
        "subtitle": building.address or building.municipality,
        "uploaded": building.uploaded,
        "status": getattr(building, f"{group}_status"),
        "reason": getattr(building, f"{group}_reason"),
        "checked_at": getattr(building, f"{group}_checked_at"),
        "checked_by": getattr(building, f"{group}_checked_by"),
        "building": building,
    } for building in buildings]


def pending_items(me, kind="", query=""):
    # lista e faqes Verification: ID-te dhe dokumentet e prones ne pritje, ma i vjetri i pari
    # kind = "" (krejt), identity, ownership ose residence
    query = query.strip()
    items = []
    if kind in ("", IDENTITY):
        items += _identity_items(query, me)
    for group in GROUPS:
        if kind in ("", group):
            items += _property_items(group, query, me)
    items.sort(key=lambda item: item["uploaded"])
    for item in items:
        item["kind_label"] = KIND_LABELS[item["kind"]]
    return items


def checked_items(me, kind="", query=""):
    # per supervizorin: ID-te dhe dokumentet qe jane kontrollu, ma i riu vendim i pari
    query = query.strip()
    items = []
    if kind in ("", IDENTITY):
        items += _identity_items(query, me, checked=True)
    for group in GROUPS:
        if kind in ("", group):
            items += _property_items(group, query, me, checked=True)
    items.sort(key=lambda item: item["checked_at"] or item["uploaded"], reverse=True)
    for item in items:
        item["kind_label"] = KIND_LABELS[item["kind"]]
    return items


def item_details(item):
    # per artikullin e hapur: dokumentet (majtas) dhe te dhenat per krahasim (djathtas)
    if item["kind"] == IDENTITY:
        person = item["person"]
        order = [kind for kind, _ in IdentityDocument.KINDS]
        files = [
            {"url_name": "identity_file", "id": doc.id, "kind": doc.kind, "label": doc.get_kind_display(),
             "pdf": doc.file.name.lower().endswith(".pdf")}
            for doc in IdentityDocument.objects.filter(user=person)
        ]
        files.sort(key=lambda f: order.index(f["kind"]))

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
    else:
        building = item["building"]
        kinds = _group_kinds(item["kind"])
        files = [
            {"url_name": "regjistrimi_document_file", "id": doc.id, "kind": doc.kind, "label": doc.get_kind_display(),
             "pdf": doc.original_name.lower().endswith(".pdf")}
            for doc in building.documents.filter(kind__in=kinds)
        ]
        files.sort(key=lambda f: kinds.index(f["kind"]))

        # emri i pronarit nga hapi i ekonomise familjare (nese osht plotesu)
        household = Household.objects.filter(dwelling__building=building).first()
        owner = f"{household.owner_first_name} {household.owner_last_name}".strip() if household else ""
        rows = [
            ("Account holder", building.user.get_full_name()),
            ("Owner (household step)", owner),
            ("Reference number", building.reference_number),
            ("Address", building.address),
            ("Municipality", building.municipality),
            ("Settlement", building.settlement),
            ("Street", building.street),
            ("House number", building.house_number),
        ]
    return files, [(label, value) for label, value in rows if value]