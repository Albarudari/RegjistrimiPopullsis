from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from pages.db.regjistrimi.models import Agriculture, Building, Dwelling, Household, Member, PersonDetails, WarDamage
from pages.login.roles import CITIZEN, role_required
from pages.logic.regjistrimi.building_service import find_existing, start_building

from .forms import (
    AgricultureForm, BuildingForm, DwellingForm, HouseholdForm, MemberFormSet, PersonForm, PinForm, VisitorFormSet,
    WarDamageForm, WarVictimFormSet,
)


# hapat e formularit (per listen majtas), si ne demo
STEPS = [
    ("The building", "Type, year, materials"),
    ("Your dwelling", "Rooms, water, heating"),
    ("Your household", "Members, visitors, amenities"),
    ("Agriculture", "Land, livestock"),
    ("About each person", "Questions for each member"),
    ("Members abroad", "Living outside Kosovo"),
    ("War damage 1998/1999", "Losses and damage"),
    ("Review", "Check and submit"),
]

# per banim kolektiv (dorm, spital psikiatrik, jetimore, burg...) jane veq 4 hapa
COLLECTIVE_STEPS = [
    ("The building", "Type, year, materials"),
    ("Residents", "People living in the institution"),
    ("About each person", "Questions for each member"),
    ("Review", "Check and submit"),
]


def side_steps(building):
    # lista majtas: cilat hapa jane kry dhe ku munet me u klikue
    step1_done = bool(building.place_kind)
    private = building.place_kind != Building.COLLECTIVE
    dwelling = Dwelling.objects.filter(building=building).first()
    step2_done = private and dwelling is not None

    # hapi 3 hapet veq kur banesa ka banore te zakonshem
    step3_open = step2_done and not dwelling.ends_interview
    household = Household.objects.filter(dwelling=dwelling).first() if step3_open else None
    step3_done = household is not None

    # hapi 4 (bujqesia) dhe 5 (personat) hapen pasi te ruhet hapi 3
    step4_done = step3_done and Agriculture.objects.filter(household=household).exists()
    step5_done = False
    if step3_done:
        member_count = household.members.count()
        saved_count = PersonDetails.objects.filter(member__household=household).count()
        step5_done = member_count > 0 and saved_count == member_count

    ref = building.reference_number
    links = {
        1: reverse("regjistrimi_building", args=[ref]),
        2: reverse("regjistrimi_dwelling", args=[ref]) if step1_done and private else None,
        3: reverse("regjistrimi_household", args=[ref]) if step3_open else None,
        4: reverse("regjistrimi_agriculture", args=[ref]) if step3_done else None,
        5: reverse("regjistrimi_people", args=[ref]) if step3_done else None,
        7: reverse("regjistrimi_war", args=[ref]) if step3_done else None,
    }
    step7_done = step3_done and WarDamage.objects.filter(household=household).exists()
    done = {1: step1_done, 2: step2_done, 3: step3_done, 4: step4_done, 5: step5_done, 7: step7_done}

    # cilat hapa i shfaqim
    if not private:
        step_list = COLLECTIVE_STEPS
    elif dwelling and dwelling.ends_interview:
        # banese pa banore (ose i pastrehe): veq ndertesa, banesa dhe kontrolli
        step_list = [STEPS[0], STEPS[1], STEPS[-1]]
    else:
        step_list = STEPS

    steps = []
    for number, (title, subtitle) in enumerate(step_list, start=1):
        steps.append({
            "number": number,
            "title": title,
            "subtitle": subtitle,
            "url": links.get(number),
            "done": done.get(number, False),
        })
    return steps


# faqja me harte, veq per CITIZEN
@role_required(CITIZEN)
def home(request):
    return render(request, "regjistrimi/home.html", {
        "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
    })


# butoni "Register property": krijon regjistrimin dhe e qon te hapi 1
@role_required(CITIZEN)
@require_POST
def building_start(request):
    form = PinForm(request.POST)
    if not form.is_valid():
        messages.error(request, "We couldn't read the location of the pin. Search the address again.")
        return redirect("regjistrimi_home")

    data = form.cleaned_data

    # e ka fillu tashma ne kete vend: vazhdo aty, mos e krijo prap
    existing = find_existing(request.user, data["latitude"], data["longitude"])
    if existing:
        messages.info(request, "You've already started registering this property. Continue where you left off.")
        return redirect("regjistrimi_building", reference=existing.reference_number)

    building = start_building(request.user, data)
    return redirect("regjistrimi_building", reference=building.reference_number)


# hapi 1: ndertesa (R1 pyetjet 1-5, C1/C2)
@role_required(CITIZEN)
def building(request, reference):
    # useri e sheh veq regjistrimin e vet
    building = get_object_or_404(Building, reference_number=reference, user=request.user)

    if request.method == "POST":
        form = BuildingForm(request.POST, instance=building)
        if form.is_valid():
            form.save()
            # banimi kolektiv s'ka hapin e baneses; hapi i banoreve vjen me vone
            if building.place_kind == Building.COLLECTIVE:
                messages.success(request, "Step 1 saved. The residents list comes next.")
                return redirect("regjistrimi_building", reference=building.reference_number)
            return redirect("regjistrimi_dwelling", reference=building.reference_number)
    else:
        form = BuildingForm(instance=building)

    return render(request, "regjistrimi/building.html", {
        "form": form,
        "building": building,
        "steps": side_steps(building),
        "current_step": 1,
    })


# hapi 2: banesa (R1 pyetjet 6-16)
@role_required(CITIZEN)
def dwelling(request, reference):
    building = get_object_or_404(Building, reference_number=reference, user=request.user)

    # pa e kry hapin 1 s'ka hap 2
    if not building.place_kind:
        messages.info(request, "Please finish the building questions first.")
        return redirect("regjistrimi_building", reference=building.reference_number)

    # banimi kolektiv s'ka pyetje per banesen
    if building.place_kind == Building.COLLECTIVE:
        return redirect("regjistrimi_building", reference=building.reference_number)

    # nese e ka plotesu me pare, e hapim me pergjigjet e vjetra
    dwelling = Dwelling.objects.filter(building=building).first()

    if request.method == "POST":
        form = DwellingForm(request.POST, instance=dwelling)
        if form.is_valid():
            dwelling = form.save(commit=False)
            dwelling.building = building
            dwelling.save()
            if dwelling.ends_interview:
                messages.info(request, "Saved. This dwelling has no usual residents, so the questionnaire ends here.")
                return redirect("regjistrimi_dwelling", reference=building.reference_number)
            return redirect("regjistrimi_household", reference=building.reference_number)
    else:
        form = DwellingForm(instance=dwelling)

    return render(request, "regjistrimi/dwelling.html", {
        "form": form,
        "building": building,
        "steps": side_steps(building),
        "current_step": 2,
    })



# hapi 3: ekonomia familjare (R2: Lista 1, Lista 2, pronesia, pajisjet)
@role_required(CITIZEN)
def household(request, reference):
    building = get_object_or_404(Building, reference_number=reference, user=request.user)
    dwelling = Dwelling.objects.filter(building=building).first()

    # pa hapin 2, ose banese pa banore: s'ka hap 3
    if dwelling is None or dwelling.ends_interview or building.place_kind == Building.COLLECTIVE:
        messages.info(request, "Please finish the dwelling questions first.")
        return redirect("regjistrimi_dwelling", reference=building.reference_number)

    # nese e ka plotesu me pare, e hapim me pergjigjet e vjetra
    household = Household.objects.filter(dwelling=dwelling).first() or Household(dwelling=dwelling)

    if request.method == "POST":
        form = HouseholdForm(request.POST, instance=household)
        members = MemberFormSet(request.POST, instance=household, prefix="members")
        visitors = VisitorFormSet(request.POST, instance=household, prefix="visitors")

        # vizitoret kontrollohen veq nese ka vizitore
        has_visitors = request.POST.get("has_visitors") == "yes"
        visitors_ok = visitors.is_valid() if has_visitors else True

        if form.is_valid() and members.is_valid() and visitors_ok:
            with transaction.atomic():
                household = form.save()
                members.instance = household
                members.save()
                if has_visitors:
                    visitors.instance = household
                    visitors.save()
                else:
                    household.visitors.all().delete()
            return redirect("regjistrimi_agriculture", reference=building.reference_number)
    else:
        form = HouseholdForm(instance=household)

        # hera e pare: anetari i pare osht vete useri (kryefamiljari)
        initial = []
        if household.pk is None:
            user = request.user
            initial = [{
                "first_name": user.first_name,
                "last_name": user.last_name,
                "personal_id": user.personal_id or "",
                "sex": user.gender,
                "date_of_birth": user.date_of_birth,
                "relation": "01",
            }]
        members = MemberFormSet(instance=household, prefix="members", initial=initial)
        visitors = VisitorFormSet(instance=household, prefix="visitors")

    return render(request, "regjistrimi/household.html", {
        "form": form,
        "members": members,
        "visitors": visitors,
        "amenities": [form[name] for name in HouseholdForm.AMENITY_NAMES],
        "building": building,
        "steps": side_steps(building),
        "current_step": 3,
    })



def load_household(request, reference):
    # merr regjistrimin e userit dhe ekonomine familjare (ose None nese s'osht ruajt hapi 3)
    building = get_object_or_404(Building, reference_number=reference, user=request.user)
    dwelling = Dwelling.objects.filter(building=building).first()
    household = Household.objects.filter(dwelling=dwelling).first() if dwelling else None
    return building, household


# hapi 4: bujqesia (R2 3-7)
@role_required(CITIZEN)
def agriculture(request, reference):
    building, household = load_household(request, reference)
    if household is None:
        messages.info(request, "Please finish the household questions first.")
        return redirect("regjistrimi_household", reference=building.reference_number)

    agri = Agriculture.objects.filter(household=household).first()

    if request.method == "POST":
        form = AgricultureForm(request.POST, instance=agri)
        if form.is_valid():
            agri = form.save(commit=False)
            agri.household = household
            agri.save()
            return redirect("regjistrimi_people", reference=building.reference_number)
    else:
        form = AgricultureForm(instance=agri)

    # rreshtat ha / ari per faqen
    land_rows = [
        ("Agricultural land", form["agri_ha"], form["agri_ari"]),
        ("Forest land", form["forest_ha"], form["forest_ari"]),
        ("Other land (yard, plot…)", form["other_ha"], form["other_ari"]),
    ]
    used_rows = [
        ("Arable land, fields", form["arable_ha"], form["arable_ari"]),
        ("Orchards", form["orchards_ha"], form["orchards_ari"]),
        ("Vineyards", form["vineyards_ha"], form["vineyards_ari"]),
        ("Nurseries", form["nurseries_ha"], form["nurseries_ari"]),
        ("Meadows and pastures", form["meadows_ha"], form["meadows_ari"]),
        ("Gardens", form["gardens_ha"], form["gardens_ari"]),
        ("Fish pond area", form["fish_ha"], form["fish_ari"]),
        ("Mushroom growing area", form["mushrooms_ha"], form["mushrooms_ari"]),
    ]

    return render(request, "regjistrimi/agriculture.html", {
        "form": form,
        "land_rows": land_rows,
        "used_rows": used_rows,
        "animals": [form[name] for name in AgricultureForm.ANIMALS],
        "building": building,
        "steps": side_steps(building),
        "current_step": 4,
    })


# hapi 5: e hap personin e pare qe s'e ka plotesu ende
@role_required(CITIZEN)
def people(request, reference):
    building, household = load_household(request, reference)
    if household is None or not household.members.exists():
        messages.info(request, "Please finish the household questions first.")
        return redirect("regjistrimi_household", reference=building.reference_number)

    member = household.members.filter(details__isnull=True).first() or household.members.first()
    return redirect("regjistrimi_person", reference=building.reference_number, member_id=member.id)


# hapi 5: pyetjet per nje person (R3)
@role_required(CITIZEN)
def person(request, reference, member_id):
    building, household = load_household(request, reference)
    if household is None:
        messages.info(request, "Please finish the household questions first.")
        return redirect("regjistrimi_household", reference=building.reference_number)

    # veq anetaret e kesaj ekonomie familjare
    member = get_object_or_404(Member, id=member_id, household=household)
    details = PersonDetails.objects.filter(member=member).first()

    if request.method == "POST":
        form = PersonForm(request.POST, instance=details, member=member)
        if form.is_valid():
            details = form.save(commit=False)
            details.member = member
            details.save()

            # vazhdo te personi tjeter qe s'osht plotesu
            next_member = household.members.filter(details__isnull=True).first()
            if next_member:
                messages.success(request, f"Saved. Next: {next_member.first_name} {next_member.last_name}.")
                return redirect("regjistrimi_person", reference=building.reference_number, member_id=next_member.id)
            messages.success(request, "Everyone in the household is saved.")
            return redirect("regjistrimi_person", reference=building.reference_number, member_id=member.id)
    else:
        form = PersonForm(instance=details, member=member)

    # skedat lart: kush osht ruajt
    saved_ids = set(PersonDetails.objects.filter(member__household=household).values_list("member_id", flat=True))
    tabs = [{"member": m, "saved": m.id in saved_ids} for m in household.members.all()]

    age = member.age if member.age is not None else 0
    difficulties = [form[name] for name in PersonForm.DIFFICULTIES]

    return render(request, "regjistrimi/person.html", {
        "form": form,
        "member": member,
        "tabs": tabs,
        "age": age,
        "show_births": member.sex == "female" and age >= 15,
        "difficulties": difficulties,
        "building": building,
        "steps": side_steps(building),
        "current_step": 5,
    })



# hapi 7: demet nga lufta 1998/1999 (R4)
@role_required(CITIZEN)
def war(request, reference):
    building, household = load_household(request, reference)
    if household is None:
        messages.info(request, "Please finish the household questions first.")
        return redirect("regjistrimi_household", reference=building.reference_number)

    damage = WarDamage.objects.filter(household=household).first() or WarDamage(household=household)

    if request.method == "POST":
        form = WarDamageForm(request.POST, instance=damage)
        victims = WarVictimFormSet(request.POST, instance=damage, prefix="victims")

        # personat kontrollohen veq nese ka humbje njerezore
        has_losses = request.POST.get("human_losses") == "yes"
        victims_ok = victims.is_valid() if has_losses else True

        if form.is_valid() and victims_ok:
            with transaction.atomic():
                damage = form.save()
                if has_losses:
                    victims.instance = damage
                    victims.save()
                else:
                    damage.victims.all().delete()
            messages.success(request, "Step 7 saved. The review comes next.")
            return redirect("regjistrimi_war", reference=building.reference_number)
    else:
        form = WarDamageForm(instance=damage)
        victims = WarVictimFormSet(instance=damage, prefix="victims")

    return render(request, "regjistrimi/war.html", {
        "form": form,
        "victims": victims,
        "counts": [form[name] for name in WarDamageForm.COUNTS],
        "building": building,
        "steps": side_steps(building),
        "current_step": 7,
    })