from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from pages.shared.contracts import administrimi_service

from pages.db.regjistrimi.models import (
    Agriculture, Building, Dwelling, Household, Member, PersonDetails, PropertyDocument, WarDamage,
)
from pages.login.models import REJECTED, VERIFIED, User
from pages.login.roles import ADMIN, CITIZEN, SUPERVISOR, TEAM_ROLES, has_any_role, has_role, role_required
from pages.logic.regjistrimi.building_service import find_or_start_building
from pages.logic.regjistrimi.document_service import (
    IDENTITY, KINDS, KIND_LABELS, checked_items, documents_by_kind, documents_complete, item_details, pending_items,
    save_property_documents, verify_identity, verify_property,
)

from .forms import (
    AgricultureForm, BuildingForm, DwellingForm, HouseholdForm, MemberFormSet, PersonForm, PinForm, VisitorFormSet,
    WarDamageForm, WarVictimFormSet, AbroadForm, MemberAbroadFormSet, ReviewForm, DocumentsForm,
)


# hapat e formularit (per listen majtas), si ne demo
STEPS = [
    ("The building", "Type, year, materials"),
    ("Your dwelling", "Rooms, water, heating"),
    ("Documents", "Your details"),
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
    docs_done = step2_done and documents_complete(building)

    # hapi 3 hapet veq kur banesa ka banore te zakonshem
    step3_open = step2_done and not dwelling.ends_interview
    household = Household.objects.filter(dwelling=dwelling).first() if step3_open else None
    step3_done = household is not None

    # hapat 4-7 hapen pasi te ruhet hapi 3
    step4_done = step3_done and Agriculture.objects.filter(household=household).exists()
    step5_done = False
    if step3_done:
        member_count = household.members.count()
        saved_count = PersonDetails.objects.filter(member__household=household).count()
        step5_done = member_count > 0 and saved_count == member_count
    step6_done = step3_done and bool(household.has_members_abroad)
    step7_done = step3_done and WarDamage.objects.filter(household=household).exists()

    # per secilin hap (sipas titullit): linku dhe a osht kry
    ref = building.reference_number
    info = {
        "The building": (reverse("regjistrimi_building", args=[ref]), step1_done),
        "Your dwelling": (reverse("regjistrimi_dwelling", args=[ref]) if step1_done and private else None, step2_done),
        "Documents": (reverse("regjistrimi_documents", args=[ref]) if step2_done else None, docs_done),
        "Your household": (reverse("regjistrimi_household", args=[ref]) if step3_open else None, step3_done),
        "Agriculture": (reverse("regjistrimi_agriculture", args=[ref]) if step3_done else None, step4_done),
        "About each person": (reverse("regjistrimi_people", args=[ref]) if step3_done else None, step5_done),
        "Members abroad": (reverse("regjistrimi_abroad", args=[ref]) if step3_done else None, step6_done),
        "War damage 1998/1999": (reverse("regjistrimi_war", args=[ref]) if step3_done else None, step7_done),
        "Review": (reverse("regjistrimi_review", args=[ref]) if step1_done else None,
                   building.status == Building.SUBMITTED),
    }

    # cilat hapa i shfaqim
    if not private:
        step_list = COLLECTIVE_STEPS
    elif dwelling and dwelling.ends_interview:
        # banese pa banore (ose i pastrehe): veq ndertesa, banesa, dokumentet dhe kontrolli
        step_list = [STEPS[0], STEPS[1], STEPS[2], STEPS[-1]]
    else:
        step_list = STEPS

    steps = []
    for number, (title, subtitle) in enumerate(step_list, start=1):
        url, done = info.get(title, (None, False))
        steps.append({
            "number": number,
            "title": title,
            "subtitle": subtitle,
            "url": url,
            "done": done,
        })
    return steps


def is_locked(request, building):
    # regjistrimi i derguar s'munet me u ndryshu
    if request.method == "POST" and building.status == Building.SUBMITTED:
        messages.info(request, "This registration is already submitted and can't be changed.")
        return True
    return False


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

    # kontrolli edhe krijimi ne te njejtin transaksion: nese e ka fillu
    # tashma ne kete vend, e hapim ate, perndryshe krijohet i ri
    building, created = find_or_start_building(request.user, data)
    if not created:
        messages.info(request, "You've already started registering this property. Continue where you left off.")
    return redirect("regjistrimi_building", reference=building.reference_number)


# hapi 1: ndertesa (R1 pyetjet 1-5, C1/C2)
@role_required(CITIZEN)
def building(request, reference):
    # useri e sheh veq regjistrimin e vet
    building = get_object_or_404(Building, reference_number=reference, user=request.user)

    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)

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

    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)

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
                messages.info(request, "Saved. This dwelling has no usual residents, so the questionnaire ends after this step.")
            return redirect("regjistrimi_documents", reference=building.reference_number)
    else:
        form = DwellingForm(instance=dwelling)

    return render(request, "regjistrimi/dwelling.html", {
        "form": form,
        "building": building,
        "steps": side_steps(building),
        "current_step": 2,
    })


def account_details(user):
    # te dhenat nga sign up, veq ato qe jane plotesu
    if user.citizenship:
        citizenship = user.citizenship.name
    elif user.citizenship_type == user.KOSOVO:
        citizenship = "Kosovo"
    else:
        citizenship = ""

    rows = [
        ("First name", user.first_name),
        ("Last name", user.last_name),
        ("Parent's name", user.parent_name),
        ("Personal number", user.personal_id or ""),
        ("Passport number", user.passport_number or ""),
        ("Date of birth", user.date_of_birth.strftime("%d.%m.%Y") if user.date_of_birth else ""),
        ("Place of birth", user.place_of_birth),
        ("Gender", user.get_gender_display() if user.gender else ""),
        ("Citizenship", citizenship),
        ("Email", user.email),
        ("Phone", user.phone_number),
    ]
    return [(label, value) for label, value in rows if value]


# hapi 3: dokumentet (te dhenat nga llogaria + pronesia + vendbanimi)
@role_required(CITIZEN)
def documents(request, reference):
    building = get_object_or_404(Building, reference_number=reference, user=request.user)

    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)

    # pa hapin 2 s'ka hap 3
    dwelling = Dwelling.objects.filter(building=building).first()
    if building.place_kind == Building.COLLECTIVE or dwelling is None:
        messages.info(request, "Please finish the dwelling questions first.")
        return redirect("regjistrimi_building", reference=building.reference_number)

    uploaded = documents_by_kind(building)

    if request.method == "POST":
        form = DocumentsForm(request.POST, request.FILES, existing_kinds=uploaded.keys())
        if form.is_valid():
            save_property_documents(building, form.files_by_kind())
            if dwelling.ends_interview:
                return redirect("regjistrimi_review", reference=building.reference_number)
            return redirect("regjistrimi_household", reference=building.reference_number)
    else:
        form = DocumentsForm(existing_kinds=uploaded.keys())

    # kutite per ngarkim: fusha, titulli, teksti ndihmes, dokumenti i ngarkuar (nese ka)
    def tile(name, title, hint):
        return {"field": form[name], "title": title, "hint": hint, "doc": uploaded.get(name)}

    ownership_tiles = [
        tile("certificate", "Property certificate", "JPG, PNG or PDF, max 5 MB"),
        tile("other_ownership", "Other official document", "Only if you have no certificate"),
    ]
    residence_tiles = [
        tile("electricity_bill", "Electricity bill", "From the last 3 months"),
        tile("water_bill", "Water bill", "From the last 3 months"),
        tile("other_address", "Other document with the address", "e.g. rental contract"),
    ]

    return render(request, "regjistrimi/documents.html", {
        "form": form,
        "ownership_tiles": ownership_tiles,
        "residence_tiles": residence_tiles,
        "building": building,
        "steps": side_steps(building),
        "current_step": 3,
        "details": account_details(request.user),
    })


# hap nje dokument te prones: veq pronari ose stafi (admin, supervizor)
@login_required
def document_file(request, document_id):
    document = get_object_or_404(PropertyDocument, id=document_id)
    is_owner = document.building.user_id == request.user.id
    if not is_owner and not has_any_role(request.user, TEAM_ROLES):
        raise Http404
    return FileResponse(document.file.open("rb"), filename=document.original_name)


# ---------------- faqja Verification: kontrolli i ID-se dhe i dokumenteve te prones ----------------

TYPE_CHOICES = [("", "All")] + [(kind, KIND_LABELS[kind]) for kind in KINDS]
# "Checked" (ID-te e kontrollume) e sheh veq supervizori
SHOW_CHOICES = [("pending", "Waiting"), ("checked", "Checked IDs")]


@role_required(ADMIN, SUPERVISOR)
def verification(request):
    is_supervisor = has_role(request.user, SUPERVISOR)
    show = request.GET.get("show", "pending")
    if show not in dict(SHOW_CHOICES) or not is_supervisor:
        show = "pending"
    kind = request.GET.get("type", "")
    if kind not in dict(TYPE_CHOICES) or show == "checked":
        kind = ""
    query = request.GET.get("q", "").strip()

    if show == "checked":
        items = checked_items(request.user, query)
    else:
        items = pending_items(request.user, kind, query)
    page_obj = Paginator(items, 25).get_page(request.GET.get("page"))

    # artikulli i hapur djathtas: ai i klikum, ose i pari ne liste
    # (veq prej listes, qe mos me hap me URL dicka qe s'osht ne pritje)
    sel = request.GET.get("sel", "")
    selected = next((item for item in items if item["key"] == sel), None)
    if selected is None and page_obj.object_list:
        selected = page_obj.object_list[0]

    files, rows = item_details(selected) if selected else ([], [])

    filters_on = []
    if show == "checked":
        filters_on.append("Checked IDs")
    if kind:
        filters_on.append(KIND_LABELS[kind])

    # mbas veprimit kthehemi ne te njejten pamje
    back = request.GET.copy()
    back.pop("sel", None)

    return render(request, "regjistrimi/verification.html", {
        "page_obj": page_obj,
        "selected": selected,
        "files": files,
        "rows": rows,
        "show": show,
        "kind": kind,
        "query": query,
        "show_choices": SHOW_CHOICES,
        "type_choices": TYPE_CHOICES,
        "filters_on": filters_on,
        "back": back.urlencode(),
        "waiting_count": len(items) if show == "pending" and not kind and not query else None,
    })


@role_required(ADMIN, SUPERVISOR)
@require_POST
def verification_action(request, kind, item_id):
    action = request.POST.get("action", "")
    only_if_pending = True
    if action == "approve":
        status = VERIFIED
    elif action == "reject":
        status = REJECTED
    elif action in ("correct_verified", "correct_rejected") and kind == IDENTITY:
        # korrigjimi i nje vendimi per ID-ne
        status = VERIFIED if action == "correct_verified" else REJECTED
        only_if_pending = False
    else:
        raise Http404
    reason = request.POST.get("reason", "")

    back = request.POST.get("back", "")
    url = reverse("regjistrimi_verification") + ("?" + back if back else "")

    # korrigjimin e bon veq supervizori
    if not only_if_pending and not has_role(request.user, SUPERVISOR):
        messages.error(request, "Only a supervisor can correct a decision.")
        return redirect(url)

    if kind == IDENTITY:
        person = get_object_or_404(User, id=item_id)
        error = verify_identity(person, request.user, status, reason, only_if_pending)
    elif kind in KINDS:
        error = verify_property(item_id, kind, status, reason, request.user)
    else:
        raise Http404

    if error:
        messages.error(request, error)
        # me gabim mbetet i hapur i njejti artikull
        return redirect(url + ("&" if back else "?") + f"sel={kind}-{item_id}")
    if only_if_pending:
        messages.success(request, f"{KIND_LABELS[kind]} {'approved' if status == VERIFIED else 'rejected'}.")
    else:
        messages.success(request, f"{KIND_LABELS[kind]} corrected to {status}.")
    return redirect(url)


# hapi 4: ekonomia familjare (R2: Lista 1, Lista 2, pronesia, pajisjet)
@role_required(CITIZEN)
def household(request, reference):
    building = get_object_or_404(Building, reference_number=reference, user=request.user)

    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)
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
        "current_step": 4,
    })



def load_household(request, reference):
    # merr regjistrimin e userit dhe ekonomine familjare (ose None nese s'osht ruajt hapi 3)
    building = get_object_or_404(Building, reference_number=reference, user=request.user)
    dwelling = Dwelling.objects.filter(building=building).first()
    household = Household.objects.filter(dwelling=dwelling).first() if dwelling else None
    return building, household


# hapi 5: bujqesia (R2 3-7)
@role_required(CITIZEN)
def agriculture(request, reference):
    building, household = load_household(request, reference)

    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)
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
        "current_step": 5,
    })


# hapi 6: e hap personin e pare qe s'e ka plotesu ende
@role_required(CITIZEN)
def people(request, reference):
    building, household = load_household(request, reference)
    if household is None or not household.members.exists():
        messages.info(request, "Please finish the household questions first.")
        return redirect("regjistrimi_household", reference=building.reference_number)

    member = household.members.filter(details__isnull=True).first() or household.members.first()
    return redirect("regjistrimi_person", reference=building.reference_number, member_id=member.id)


# hapi 6: pyetjet per nje person (R3)
@role_required(CITIZEN)
def person(request, reference, member_id):
    building, household = load_household(request, reference)

    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)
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
            return redirect("regjistrimi_abroad", reference=building.reference_number)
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
        "current_step": 6,
    })



# hapi 8: demet nga lufta 1998/1999 (R4)
@role_required(CITIZEN)
def war(request, reference):
    building, household = load_household(request, reference)

    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)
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
            return redirect("regjistrimi_review", reference=building.reference_number)
    else:
        form = WarDamageForm(instance=damage)
        victims = WarVictimFormSet(instance=damage, prefix="victims")

    return render(request, "regjistrimi/war.html", {
        "form": form,
        "victims": victims,
        "counts": [form[name] for name in WarDamageForm.COUNTS],
        "building": building,
        "steps": side_steps(building),
        "current_step": 8,
    })



# hapi 7: anetaret qe jetojne jashte Kosoves (S1)
@role_required(CITIZEN)
def abroad(request, reference):
    building, household = load_household(request, reference)
    if is_locked(request, building):
        return redirect("regjistrimi_review", reference=building.reference_number)
    if household is None:
        messages.info(request, "Please finish the household questions first.")
        return redirect("regjistrimi_household", reference=building.reference_number)

    if request.method == "POST":
        form = AbroadForm(request.POST, instance=household)
        people_abroad = MemberAbroadFormSet(request.POST, instance=household, prefix="abroad")

        # personat kontrollohen veq nese u tha "Yes"
        has_abroad = request.POST.get("has_members_abroad") == "yes"
        people_ok = people_abroad.is_valid() if has_abroad else True

        if form.is_valid() and people_ok:
            with transaction.atomic():
                form.save()
                if has_abroad:
                    people_abroad.save()
                else:
                    household.members_abroad.all().delete()
            return redirect("regjistrimi_war", reference=building.reference_number)
    else:
        form = AbroadForm(instance=household)
        people_abroad = MemberAbroadFormSet(instance=household, prefix="abroad")

    return render(request, "regjistrimi/abroad.html", {
        "form": form,
        "people_abroad": people_abroad,
        "building": building,
        "steps": side_steps(building),
        "current_step": 7,
    })


# hapi i fundit: kontrolli dhe dergimi
@role_required(CITIZEN)
def review(request, reference):
    building = get_object_or_404(Building, reference_number=reference, user=request.user)
    steps = side_steps(building)

    # hapat qe s'jane kry ende (pa vete "Review")
    missing = [step for step in steps if step["title"] != "Review" and not step["done"]]

    dwelling = Dwelling.objects.filter(building=building).first()
    household = Household.objects.filter(dwelling=dwelling).first() if dwelling else None
    agriculture = Agriculture.objects.filter(household=household).first() if household else None
    war_damage = WarDamage.objects.filter(household=household).first() if household else None

    if request.method == "POST" and building.status != Building.SUBMITTED:
        form = ReviewForm(request.POST)
        if missing:
            messages.error(request, "Some steps aren't finished yet.")
        elif form.is_valid():
            # census-i duhet me qene i hapur (e kontrollon Administrimi)
            if not administrimi_service().is_period_open():
                messages.error(request, "The census period is closed. Your form was not submitted.")
                return redirect("regjistrimi_review", reference=building.reference_number)
            building.status = Building.SUBMITTED
            building.submitted_at = timezone.now()
            building.save(update_fields=["status", "submitted_at"])
            # ketu me vone: njoftimi per adminin (Observer, SubmissionEvent)
            messages.success(request, "Census form submitted.")
            return redirect("regjistrimi_review", reference=building.reference_number)
    else:
        form = ReviewForm()

    # personat: kush i ka plotesu pyetjet personale
    members = []
    if household:
        saved_ids = set(PersonDetails.objects.filter(member__household=household).values_list("member_id", flat=True))
        members = [{"member": m, "saved": m.id in saved_ids} for m in household.members.all()]

    return render(request, "regjistrimi/review.html", {
        "form": form,
        "missing": missing,
        "dwelling": dwelling,
        "household": household,
        "agriculture": agriculture,
        "war_damage": war_damage,
        "members": members,
        "building": building,
        "steps": side_steps(building),
        "current_step": len(steps),
    })