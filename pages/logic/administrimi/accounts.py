from datetime import date, datetime, time

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils import timezone
from django.utils.dateparse import parse_date

from pages.db.administrimi.models import BlockedEmail, ChangeLog
from pages.login.roles import is_main_supervisor
from pages.shared.contracts import regjistrimi_service

User = get_user_model()

# fushat qe supervizori munet me i ndryshu: emri ne model, teksti ne faqe
EDIT_FIELDS = [
    ("first_name", "First name"),
    ("last_name", "Last name"),
    ("email", "Email"),
    ("phone_number", "Phone"),
    ("personal_id", "Personal no."),
    ("passport_number", "Passport"),
    ("date_of_birth", "Date of birth"),
]

# tabat e rreshtit te hapur te Citizens
OPEN_TABS = [
    ("household", "Household"),
    ("members", "Members"),
    ("account", "Account"),
    ("history", "History"),
    ("edits", "Staff edits"),
]


def who(user):
    if user is None:
        return "—"
    return user.get_full_name() or user.email


def edit_person(person, me, data):
    # kthen (gabimi, sa ndryshime), qdo ndryshim ruhet ne histori
    if person.is_superuser and not is_main_supervisor(me):
        return "The main supervisor is protected.", 0

    clean = {}
    for field, label in EDIT_FIELDS:
        clean[field] = (data.get(field) or "").strip()

    if not clean["first_name"] or not clean["last_name"]:
        return "First and last name are required.", 0
    try:
        validate_email(clean["email"])
    except ValidationError:
        return "Enter a valid email.", 0
    if User.objects.filter(email__iexact=clean["email"]).exclude(id=person.id).exists():
        return "Another account already uses this email.", 0
    if clean["personal_id"]:
        if not (clean["personal_id"].isdigit() and len(clean["personal_id"]) == 10):
            return "The personal number must have exactly 10 digits.", 0
        if User.objects.filter(personal_id=clean["personal_id"]).exclude(id=person.id).exists():
            return "Another account already uses this personal number.", 0
    elif person.citizenship_type != "foreign":
        return "Citizens of Kosovo need a personal number.", 0

    birth = None
    if clean["date_of_birth"]:
        try:
            birth = parse_date(clean["date_of_birth"])
        except ValueError:
            birth = None
        if birth is None:
            return "Enter the date of birth as a date.", 0

    changes = []
    changed_fields = []
    for field, label in EDIT_FIELDS:
        old = getattr(person, field)
        new = birth if field == "date_of_birth" else clean[field]
        # fusha bosh behet None nese modeli e lejon
        if new == "" and person._meta.get_field(field).null:
            new = None
        if (old or "") != (new or ""):
            changes.append(ChangeLog(
                account=person,
                changed_by=me,
                kind=ChangeLog.EDIT,
                field=label,
                before=str(old or "—"),
                after=str(new or "—"),
            ))
            setattr(person, field, new)
            changed_fields.append(field)

    if changed_fields:
        person.save(update_fields=changed_fields)
        ChangeLog.objects.bulk_create(changes)
    return "", len(changes)


def set_active(person, me, active):
    # aktivizo ose deaktivizo, kthen tekstin e gabimit ose bosh
    if person.id == me.id:
        return "You cannot deactivate your own account."
    if person.is_superuser:
        return "The main supervisor cannot be deactivated."
    if person.is_active == active:
        return ""
    User.objects.filter(id=person.id).update(is_active=active)
    ChangeLog.objects.create(
        account=person,
        changed_by=me,
        kind=ChangeLog.STATUS,
        field="Account",
        before="Deactivated" if active else "Active",
        after="Active" if active else "Deactivated",
    )
    return ""


def is_blocked(email):
    return BlockedEmail.objects.filter(email__iexact=(email or "").strip()).exists()


def block_email(email, me, account=None):
    email = (email or "").strip().lower()
    item, created = BlockedEmail.objects.get_or_create(email=email, defaults={"blocked_by": me})
    if created and account:
        ChangeLog.objects.create(account=account, changed_by=me, kind=ChangeLog.BLOCK,
                                 field="Help requests", before="Allowed", after="Blocked")


def unblock_email(email, me, account=None):
    deleted, _ = BlockedEmail.objects.filter(email__iexact=(email or "").strip()).delete()
    if deleted and account:
        ChangeLog.objects.create(account=account, changed_by=me, kind=ChangeLog.BLOCK,
                                 field="Help requests", before="Blocked", after="Allowed")


def household_info(person):
    # familja permes sherbimit te regjistrimit, None deri sa te jete gati
    try:
        service = regjistrimi_service()
    except ImportError:
        return None
    return service.household_of(person)


def as_datetime(value):
    # disa data jane pa ore, i bajme datetime qe me u rradhit bashke
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return timezone.make_aware(datetime.combine(value, time.min))
    return None


def person_history(person):
    items = []
    for h in person.help_requests.all():
        items.append({"when": h.created_at, "what": "Help request: " + h.get_topic_display() + " · " + h.state_label(), "by": ""})
    for f in person.flags.select_related("flagged_by", "resolved_by"):
        items.append({"when": f.created_at, "what": "Flagged: " + f.get_reason_display(), "by": who(f.flagged_by), "red": True})
        if f.resolved_at:
            items.append({"when": f.resolved_at, "what": "Flag resolved: " + f.get_outcome_display(), "by": who(f.resolved_by)})
    for c in person.changes.select_related("changed_by"):
        items.append({"when": c.created_at, "what": c.field + " changed", "before": c.before, "after": c.after, "by": who(c.changed_by)})
    accepted = as_datetime(getattr(person, "declaration_accepted_at", None))
    if accepted:
        items.append({"when": accepted, "what": "Declaration accepted", "by": ""})
    items.append({"when": person.date_joined, "what": "Account created", "by": ""})
    items.sort(key=lambda i: i["when"], reverse=True)
    return items


def person_details(person):
    # krejt qka i duhet rreshtit te hapur te supervizorit
    household = household_info(person)
    ages = {"adults": 0, "children": 0, "older": 0}
    if household:
        for member in household["members"]:
            age = member["age"] or 0
            if age < 18:
                ages["children"] += 1
            elif age < 65:
                ages["adults"] += 1
            else:
                ages["older"] += 1
    flags = person.flags.all()
    return {
        "household": household,
        "ages": ages,
        "history": person_history(person),
        "edits": person.changes.filter(kind=ChangeLog.EDIT).select_related("changed_by"),
        "flags_total": flags.count(),
        "flags_waiting": flags.filter(resolved_at__isnull=True).count(),
        "blocked": is_blocked(person.email),
    }