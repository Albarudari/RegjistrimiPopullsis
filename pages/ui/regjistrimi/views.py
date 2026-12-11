from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from pages.db.regjistrimi.models import Building, Dwelling, Household
from pages.login.roles import CITIZEN, role_required
from pages.logic.regjistrimi.building_service import find_existing, start_building

from .forms import BuildingForm, DwellingForm, HouseholdForm, MemberFormSet, PinForm, VisitorFormSet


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
    step3_done = step3_open and Household.objects.filter(dwelling=dwelling).exists()

    links = {
        1: reverse("regjistrimi_building", args=[building.reference_number]),
        2: reverse("regjistrimi_dwelling", args=[building.reference_number]) if step1_done and private else None,
        3: reverse("regjistrimi_household", args=[building.reference_number]) if step3_open else None,
    }
    done = {1: step1_done, 2: step2_done, 3: step3_done}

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
            messages.success(request, "Step 3 saved. Agriculture comes next.")
            return redirect("regjistrimi_household", reference=building.reference_number)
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