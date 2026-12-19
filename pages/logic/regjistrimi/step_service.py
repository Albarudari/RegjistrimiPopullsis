from django.db import transaction
from django.utils import timezone

from pages.db.regjistrimi.models import (
    MUNICIPALITIES, Agriculture, Building, Dwelling, Household, Member, MemberAbroad, PersonDetails,
    PropertyDocument, TemporaryResident, WarDamage, WarVictim,
)
from pages.shared.contracts import administrimi_service

from .document_service import documents_complete

# format (ModelForm) i marrin modelet prej ketu, qe prezantimi mos me importu direkt prej db
__all__ = [
    "MUNICIPALITIES", "Agriculture", "Building", "Dwelling", "Household", "Member", "MemberAbroad",
    "PersonDetails", "PropertyDocument", "TemporaryResident", "WarDamage", "WarVictim",
]


# ---------------- leximet ----------------

def get_building(user, reference):
    # useri e merr veq regjistrimin e vet, perndryshe None
    return Building.objects.filter(reference_number=reference, user=user).first()


def is_collective(building):
    return building.place_kind == Building.COLLECTIVE


def is_submitted(building):
    return building.status == Building.SUBMITTED


def get_dwelling(building):
    return Dwelling.objects.filter(building=building).first()


def get_household(building):
    dwelling = get_dwelling(building)
    return Household.objects.filter(dwelling=dwelling).first() if dwelling else None


def get_or_new_household(dwelling):
    # nese s'osht ruajt ende, kthen nje te ri (pa e ruajt)
    return Household.objects.filter(dwelling=dwelling).first() or Household(dwelling=dwelling)


def get_agriculture(household):
    return Agriculture.objects.filter(household=household).first() if household else None


def get_war_damage(household):
    return WarDamage.objects.filter(household=household).first() if household else None


def get_or_new_war_damage(household):
    return get_war_damage(household) or WarDamage(household=household)


def has_members(household):
    return household is not None and household.members.exists()


def first_member_to_fill(household):
    # personi i pare qe s'e ka plotesu ende, ose i pari ne liste
    return household.members.filter(details__isnull=True).first() or household.members.first()


def next_unsaved_member(household):
    return household.members.filter(details__isnull=True).first()


def get_member(household, member_id):
    # veq anetaret e kesaj ekonomie familjare
    return Member.objects.filter(id=member_id, household=household).first()


def get_person_details(member):
    return PersonDetails.objects.filter(member=member).first()


def member_tabs(household):
    # kush i ka plotesu pyetjet personale
    if household is None:
        return []
    saved_ids = set(PersonDetails.objects.filter(member__household=household).values_list("member_id", flat=True))
    return [{"member": m, "saved": m.id in saved_ids} for m in household.members.all()]


def get_document_for(user, document_id, is_team):
    # dokumenti i prones: veq pronari ose stafi, perndryshe None
    document = PropertyDocument.objects.filter(id=document_id).select_related("building").first()
    if document is None:
        return None
    if document.building.user_id != user.id and not is_team:
        return None
    return document


# ---------------- hapat: cilat jane kry dhe cilat hapen ----------------

def step_status(building):
    private = not is_collective(building)
    dwelling = get_dwelling(building)

    building_done = bool(building.place_kind)
    dwelling_done = private and dwelling is not None
    documents_done = dwelling_done and documents_complete(building)

    # hapi i ekonomise familjare hapet veq kur banesa ka banore te zakonshem
    household_open = dwelling_done and not dwelling.ends_interview
    household = Household.objects.filter(dwelling=dwelling).first() if household_open else None
    household_done = household is not None

    people_done = False
    if household_done:
        member_count = household.members.count()
        saved_count = PersonDetails.objects.filter(member__household=household).count()
        people_done = member_count > 0 and saved_count == member_count

    return {
        "private": private,
        "ends_interview": bool(dwelling and dwelling.ends_interview),
        "submitted": is_submitted(building),
        "done": {
            "building": building_done,
            "dwelling": dwelling_done,
            "documents": documents_done,
            "household": household_done,
            "agriculture": household_done and Agriculture.objects.filter(household=household).exists(),
            "people": people_done,
            "abroad": household_done and bool(household.has_members_abroad),
            "war": household_done and WarDamage.objects.filter(household=household).exists(),
            # hapi i banoreve per banim kolektiv s'osht bo ende
            "residents": False,
        },
        "open": {
            "dwelling": building_done and private,
            "documents": dwelling_done,
            "household": household_open,
            "rest": household_done,
            "review": building_done,
        },
    }


def visible_steps(status):
    # banim kolektiv: 4 hapa; banese pa banore: 4 hapa; perndryshe 9
    if not status["private"]:
        return ["building", "residents", "people", "review"]
    if status["ends_interview"]:
        return ["building", "dwelling", "documents", "review"]
    return ["building", "dwelling", "documents", "household", "agriculture", "people", "abroad", "war", "review"]


def missing_steps(building):
    status = step_status(building)
    return [key for key in visible_steps(status) if key != "review" and not status["done"][key]]


# ---------------- ruajtjet ----------------

def save_form(form):
    return form.save()


def save_dwelling(building, form):
    dwelling = form.save(commit=False)
    dwelling.building = building
    dwelling.save()
    return dwelling


@transaction.atomic
def save_household(form, members, visitors, has_visitors):
    household = form.save()
    members.instance = household
    members.save()
    if has_visitors:
        visitors.instance = household
        visitors.save()
    else:
        household.visitors.all().delete()
    return household


def save_agriculture(household, form):
    agri = form.save(commit=False)
    agri.household = household
    agri.save()
    return agri


def save_person(member, form):
    details = form.save(commit=False)
    details.member = member
    details.save()
    return details


@transaction.atomic
def save_war(form, victims, has_losses):
    damage = form.save()
    if has_losses:
        victims.instance = damage
        victims.save()
    else:
        damage.victims.all().delete()
    return damage


@transaction.atomic
def save_abroad(household, form, people_abroad, has_abroad):
    form.save()
    if has_abroad:
        people_abroad.save()
    else:
        household.members_abroad.all().delete()


# ---------------- dergimi ----------------

def submit(building):
    # kthen "" kur dergohet, ose tekstin e gabimit
    if missing_steps(building):
        return "Some steps aren't finished yet."
    # census-i duhet me qene i hapur (e kontrollon Administrimi permes kontrates)
    if not administrimi_service().is_period_open():
        return "The census period is closed. Your form was not submitted."
    changed = (
        Building.objects.filter(id=building.id)
        .exclude(status=Building.SUBMITTED)
        .update(status=Building.SUBMITTED, submitted_at=timezone.now())
    )
    if not changed:
        return "This registration is already submitted and can't be changed."
    return ""