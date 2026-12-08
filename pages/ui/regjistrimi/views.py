from django.conf import settings
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from pages.db.regjistrimi.models import Building
from pages.login.roles import CITIZEN, role_required
from pages.logic.regjistrimi.building_service import find_existing, start_building

from .forms import BuildingForm, PinForm


# hapat e formularit (per listen majtas)
STEPS = [
    ("The building", "Address, type, units"),
    ("Your dwelling", "Rooms, utilities"),
    ("Your household", "Members, agriculture"),
    ("About each person", "Demographics, work"),
    ("Abroad and war", "Members abroad, damage"),
    ("Review", "Check and submit"),
]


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
            messages.success(request, "Step 1 saved. The dwelling questions come next.")
            return redirect("regjistrimi_building", reference=building.reference_number)
    else:
        form = BuildingForm(instance=building)

    return render(request, "regjistrimi/building.html", {
        "form": form,
        "building": building,
        "steps": STEPS,
        "current_step": 1,
    })