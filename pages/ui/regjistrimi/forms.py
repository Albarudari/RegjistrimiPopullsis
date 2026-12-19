from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

# modelet merren permes shtreses se logjikes (prezantimi s'e prek db direkt)
from pages.logic.regjistrimi.step_service import (
    MUNICIPALITIES, Agriculture, Building, Dwelling, Household, Member, PersonDetails, TemporaryResident,
    MemberAbroad, WarDamage, WarVictim,
)
from pages.login.validators import normalize_phone


class PinForm(forms.Form):
    # te dhenat qe vijne prej pinit ne harte (forma e fshehur)
    address = forms.CharField(max_length=255, required=False)
    municipality = forms.CharField(max_length=100, required=False)
    settlement = forms.CharField(max_length=100, required=False)
    street = forms.CharField(max_length=150, required=False)
    house_number = forms.CharField(max_length=10, required=False)
    latitude = forms.DecimalField(max_digits=9, decimal_places=6, min_value=-90, max_value=90)
    longitude = forms.DecimalField(max_digits=9, decimal_places=6, min_value=-180, max_value=180)
    pin_moved = forms.BooleanField(required=False)

    def clean_municipality(self):
        # Google here e jep komunen ndryshe (p.sh. "Pristina"): e mbajme veq nese osht ne liste
        value = self.cleaned_data["municipality"]
        return value if value in MUNICIPALITIES else ""


class BuildingForm(forms.ModelForm):
    # me shume zgjedhje; ruhet si tekst "dormitory,prison" te institution_types
    institution_list = forms.MultipleChoiceField(
        choices=Building.INSTITUTION_TYPES, required=False,
        widget=forms.CheckboxSelectMultiple(),
    )

    # pyetjet per ndertese private dhe per banim kolektiv
    PRIVATE_FIELDS = [
        "is_residential", "building_type", "legalised", "dwellings_owned", "year_built", "floors",
        "wall_material", "wall_material_other",
        "has_insulation", "has_facade", "has_basement", "has_garage", "has_solar_panels", "has_lift",
    ]
    COLLECTIVE_FIELDS = [
        "collective_type", "collective_ownership", "collective_buildings",
        "private_households", "private_household_members", "has_institutional",
        "institutional_households", "institutional_residents", "temporarily_present",
    ]

    class Meta:
        model = Building
        fields = [
            "municipality", "settlement", "street", "house_number", "entrance_number", "dwelling_number",
            "place_kind",
            "is_residential", "building_type", "legalised", "dwellings_owned", "year_built", "floors",
            "wall_material", "wall_material_other",
            "has_insulation", "has_facade", "has_basement", "has_garage", "has_solar_panels",
            "has_lift", "has_ramp",
            "collective_type", "collective_ownership", "collective_buildings",
            "private_households", "private_household_members", "has_institutional",
            "institutional_households", "institutional_residents", "temporarily_present",
        ]
        widgets = {
            "place_kind": forms.RadioSelect(),
            "is_residential": forms.RadioSelect(),
            "building_type": forms.RadioSelect(),
            "legalised": forms.RadioSelect(),
            "wall_material": forms.RadioSelect(),
            "has_lift": forms.RadioSelect(),
            "has_ramp": forms.RadioSelect(),
            "collective_type": forms.RadioSelect(),
            "collective_ownership": forms.RadioSelect(),
            "has_institutional": forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # pa opsionin "---------" te radio butonat
        for name in ["place_kind", "is_residential", "building_type", "legalised", "wall_material",
                     "has_lift", "has_ramp", "collective_type", "collective_ownership", "has_institutional"]:
            self.fields[name].choices = [c for c in self.fields[name].choices if c[0] != ""]

        # adresa
        self.fields["municipality"].required = True
        self.fields["settlement"].required = True
        self.fields["place_kind"].required = True
        self.fields["municipality"].choices = [("", "Choose...")] + [(m, m) for m in MUNICIPALITIES]

        self.fields["settlement"].widget.attrs["placeholder"] = "Prishtinë"
        self.fields["street"].widget.attrs["placeholder"] = "Rruga Isa Kastrati"
        self.fields["house_number"].widget.attrs["placeholder"] = "188"
        self.fields["entrance_number"].widget.attrs["placeholder"] = "1"
        self.fields["dwelling_number"].widget.attrs["placeholder"] = "4"
        self.fields["dwellings_owned"].widget.attrs["placeholder"] = "1"
        self.fields["year_built"].widget.attrs["placeholder"] = "1998"
        self.fields["floors"].widget.attrs["placeholder"] = "2"

        # llojet e institucionit qe jane ruajt me pare
        if self.instance.institution_types:
            self.initial["institution_list"] = self.instance.institution_types.split(",")

    def require(self, cleaned, names):
        # mesazh i njejte per krejt pyetjet e detyrueshme
        for name in names:
            if cleaned.get(name) in (None, ""):
                self.add_error(name, "Please answer this question.")

    def clean(self):
        cleaned = super().clean()
        kind = cleaned.get("place_kind")

        # ramp-a pyetet gjithmone
        self.require(cleaned, ["has_ramp"])

        if kind == Building.PRIVATE:
            self.require(cleaned, ["is_residential", "legalised", "year_built", "floors", "wall_material", "has_lift"])

            # lloji pyetet veq per ndertese banimi
            if cleaned.get("is_residential") == Building.RESIDENTIAL:
                self.require(cleaned, ["building_type"])
            else:
                cleaned["building_type"] = ""

            if cleaned.get("wall_material") == Building.WALL_OTHER:
                self.require(cleaned, ["wall_material_other"])
            else:
                cleaned["wall_material_other"] = ""

            # viti i ndertimit s'munet me qene ne te ardhmen
            year = cleaned.get("year_built")
            if year and not 1800 <= year <= timezone.now().year:
                self.add_error("year_built", "Enter a real year.")

            # e fshijme krejt qka osht per banim kolektiv
            for name in self.COLLECTIVE_FIELDS:
                cleaned[name] = None if name in ["collective_buildings", "private_households", "private_household_members",
                                                 "institutional_households", "institutional_residents", "temporarily_present"] else ""
            cleaned["institution_list"] = []

        elif kind == Building.COLLECTIVE:
            self.require(cleaned, ["collective_type", "collective_ownership", "has_institutional"])

            # lloji i institucionit (dorm, spital psikiatrik, jetimore, burg...) kerkohet gjithmone
            if not cleaned.get("institution_list"):
                self.add_error("institution_list", "Choose at least one type.")

            if cleaned.get("has_institutional") == "yes":
                self.require(cleaned, ["institutional_households", "institutional_residents"])
            else:
                cleaned["institutional_households"] = None
                cleaned["institutional_residents"] = None
                cleaned["temporarily_present"] = None

            # e fshijme krejt qka osht per ndertese private
            for name in self.PRIVATE_FIELDS:
                if name.startswith("has_"):
                    cleaned[name] = False if name != "has_lift" else ""
                elif name in ["dwellings_owned", "year_built", "floors"]:
                    cleaned[name] = None
                else:
                    cleaned[name] = ""

        return cleaned

    def save(self, commit=True):
        building = super().save(commit=False)
        # lista e institucioneve ruhet si tekst
        building.institution_types = ",".join(self.cleaned_data.get("institution_list") or [])
        if commit:
            building.save()
        return building


class DwellingForm(forms.ModelForm):
    # pyetjet qe kerkohen veq kur ka banore te zakonshem
    LIVED_IN_FIELDS = [
        "households", "usual_residents", "rooms", "floor_area", "has_business_rooms",
        "water_supply", "toilet", "bathroom", "sewage", "kitchen", "heating",
    ]
    NUMBER_FIELDS = ["households", "usual_residents", "rooms", "floor_area", "business_rooms", "business_area"]

    class Meta:
        model = Dwelling
        fields = [
            "dwelling_type", "usage",
            "households", "usual_residents",
            "rooms", "floor_area", "has_business_rooms", "business_rooms", "business_area",
            "water_supply", "toilet", "bathroom", "sewage", "kitchen",
            "heating", "heating_energy",
        ]
        widgets = {
            "dwelling_type": forms.RadioSelect(),
            "usage": forms.RadioSelect(),
            "has_business_rooms": forms.RadioSelect(),
            "water_supply": forms.RadioSelect(),
            "toilet": forms.RadioSelect(),
            "bathroom": forms.RadioSelect(),
            "sewage": forms.RadioSelect(),
            "kitchen": forms.RadioSelect(),
            "heating": forms.RadioSelect(),
            "heating_energy": forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # pa opsionin "---------" te radio butonat
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.RadioSelect):
                field.choices = [c for c in field.choices if c[0] != ""]

        self.fields["dwelling_type"].required = True
        self.fields["households"].widget.attrs["placeholder"] = "1"
        self.fields["usual_residents"].widget.attrs["placeholder"] = "3"
        self.fields["rooms"].widget.attrs["placeholder"] = "4"
        self.fields["floor_area"].widget.attrs["placeholder"] = "110"

    def require(self, cleaned, names):
        # mesazh i njejte per krejt pyetjet e detyrueshme
        for name in names:
            if cleaned.get(name) in (None, ""):
                self.add_error(name, "Please answer this question.")

    def clear(self, cleaned, names):
        # i fshin pergjigjet qe s'vlejne me (numrat None, tjerat "")
        for name in names:
            cleaned[name] = None if name in self.NUMBER_FIELDS else ""

    def clean(self):
        cleaned = super().clean()

        # i pastrehe: s'ka pyetje tjera
        if cleaned.get("dwelling_type") == Dwelling.HOMELESS:
            self.clear(cleaned, ["usage", "business_rooms", "business_area", "heating_energy"] + self.LIVED_IN_FIELDS)
            return cleaned

        self.require(cleaned, ["usage"])

        if cleaned.get("usage") in Dwelling.LIVED_IN:
            # ka banore te zakonshem: pyetjet 10-19 jane te detyrueshme
            self.require(cleaned, self.LIVED_IN_FIELDS)

            if cleaned.get("has_business_rooms") == "yes":
                self.require(cleaned, ["business_rooms", "business_area"])
            else:
                self.clear(cleaned, ["business_rooms", "business_area"])

            # pyetja 20 veq nese ka ngrohje
            if cleaned.get("heating") and cleaned.get("heating") != Dwelling.NO_HEATING:
                self.require(cleaned, ["heating_energy"])
            else:
                self.clear(cleaned, ["heating_energy"])
        else:
            # pa banore te zakonshem: intervista mbaron ketu
            self.clear(cleaned, ["business_rooms", "business_area", "heating_energy"] + self.LIVED_IN_FIELDS)

        return cleaned


class HouseholdForm(forms.ModelForm):
    AMENITY_NAMES = [name for name, label in Household.AMENITIES]

    class Meta:
        model = Household
        fields = [
            "has_visitors", "ownership", "owner_first_name", "owner_last_name", "owner_sex",
            "has_tv", "tv_type", "has_fridge", "has_washing_machine", "has_dishwasher", "has_boiler",
            "has_landline", "has_mobile", "has_microwave", "has_air_conditioner", "has_dryer",
            "has_freezer", "has_computer", "has_solar_panel", "has_internet", "internet_type",
            "has_car", "has_van", "has_parking",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # pyetjet me zgjedhje si karta (radio), pa opsionin "---------"
        for name in ["has_visitors", "ownership", "tv_type", "internet_type"] + self.AMENITY_NAMES:
            field = self.fields[name]
            field.widget = forms.RadioSelect()
            field.choices = [c for c in field.choices if c[0] != ""]

        self.fields["owner_sex"].choices = [("", "Choose...")] + [c for c in self.fields["owner_sex"].choices if c[0] != ""]

    def require(self, cleaned, names):
        for name in names:
            if cleaned.get(name) in (None, ""):
                self.add_error(name, "Please answer this question.")

    def clean(self):
        cleaned = super().clean()
        self.require(cleaned, ["has_visitors", "ownership"] + self.AMENITY_NAMES)

        # lloji i sinjalit / lidhjes veq nese e ka
        if cleaned.get("has_tv") == "yes":
            self.require(cleaned, ["tv_type"])
        else:
            cleaned["tv_type"] = ""
        if cleaned.get("has_internet") == "yes":
            self.require(cleaned, ["internet_type"])
        else:
            cleaned["internet_type"] = ""
        return cleaned


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = [
            "first_name", "last_name", "parent_name", "personal_id", "sex", "date_of_birth",
            "relation", "family_number", "family_status", "presence", "absence_reason",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "family_number": forms.NumberInput(attrs={"min": 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ["sex", "relation", "family_status", "absence_reason"]:
            self.fields[name].choices = [("", "Choose...")] + [c for c in self.fields[name].choices if c[0] != ""]
        self.fields["presence"].choices = [c for c in self.fields["presence"].choices if c[0] != ""]
        self.fields["personal_id"].widget.attrs["placeholder"] = "10 digits"

    def clean(self):
        cleaned = super().clean()
        # arsyeja e mungeses veq nese mungon
        if cleaned.get("presence") == Member.ABSENT:
            if not cleaned.get("absence_reason"):
                self.add_error("absence_reason", "Please choose a reason.")
        else:
            cleaned["absence_reason"] = ""
        return cleaned


class BaseMemberFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        # duhet saktesisht nje kryefamiljar
        heads = 0
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
            if form.cleaned_data.get("relation") == Member.HEAD:
                heads += 1
        if heads != 1:
            raise ValidationError("The household needs exactly one head of household.")


# disa anetare njeheresh (formset): te pakten 1
MemberFormSet = forms.inlineformset_factory(
    Household, Member, form=MemberForm, formset=BaseMemberFormSet,
    extra=0, min_num=1, validate_min=True, can_delete=True,
)


class VisitorForm(forms.ModelForm):
    class Meta:
        model = TemporaryResident
        fields = [
            "first_name", "last_name", "parent_name", "sex", "date_of_birth",
            "residence", "municipality", "settlement", "country", "reason",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ["sex", "residence", "municipality", "reason"]:
            self.fields[name].choices = [("", "Choose...")] + [c for c in self.fields[name].choices if c[0] != ""]

    def clean(self):
        cleaned = super().clean()
        # ne Kosove: komuna + vendbanimi; jashte: shteti
        if cleaned.get("residence") == TemporaryResident.IN_KOSOVO:
            for name in ["municipality", "settlement"]:
                if not cleaned.get(name):
                    self.add_error(name, "Please answer this question.")
            cleaned["country"] = ""
        elif cleaned.get("residence") == TemporaryResident.OUTSIDE:
            if not cleaned.get("country"):
                self.add_error("country", "Please choose a country.")
            cleaned["municipality"] = ""
            cleaned["settlement"] = ""
        return cleaned


VisitorFormSet = forms.inlineformset_factory(
    Household, TemporaryResident, form=VisitorForm,
    extra=0, can_delete=True,
)


def radios(form, names):
    # i kthen fushat ne radio (karta), pa opsionin "---------"
    for name in names:
        field = form.fields[name]
        field.widget = forms.RadioSelect()
        field.choices = [c for c in field.choices if c[0] != ""]


def selects(form, names):
    # lista me "Choose..." si opsion i pare
    for name in names:
        field = form.fields[name]
        field.choices = [("", "Choose...")] + [c for c in field.choices if c[0] != ""]


class StepForm(forms.ModelForm):
    # ndihmesit e perbashket per formularet e hapave 4 dhe 5
    NUMBER_FIELDS = []

    def require(self, cleaned, names):
        for name in names:
            if cleaned.get(name) in (None, ""):
                self.add_error(name, "Please answer this question.")

    def clear(self, cleaned, names):
        # i fshin pergjigjet qe s'vlejne me
        for name in names:
            if name in self.NUMBER_FIELDS:
                cleaned[name] = None
            elif isinstance(self.fields[name], forms.BooleanField):
                cleaned[name] = False
            else:
                cleaned[name] = ""


class AgricultureForm(StepForm):
    LAND = ["agri_ha", "agri_ari", "forest_ha", "forest_ari", "other_ha", "other_ari"]
    USED = ["arable_ha", "arable_ari", "orchards_ha", "orchards_ari", "vineyards_ha", "vineyards_ari",
            "nurseries_ha", "nurseries_ari", "meadows_ha", "meadows_ari", "gardens_ha", "gardens_ari",
            "fish_ha", "fish_ari", "mushrooms_ha", "mushrooms_ari"]
    ANIMALS = ["cattle", "dairy_cows", "sheep", "goats", "pigs", "equines", "poultry", "beehives"]
    NUMBER_FIELDS = LAND + USED + ANIMALS

    class Meta:
        model = Agriculture
        exclude = ["household"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        radios(self, ["has_land", "uses_agri_land", "has_animals", "sold_products"])
        for name in self.NUMBER_FIELDS:
            self.fields[name].widget.attrs.update({"min": 0, "placeholder": "0"})

    def clean(self):
        cleaned = super().clean()
        self.require(cleaned, ["has_land", "has_animals"])

        if cleaned.get("has_land") == "yes":
            # te pakten nje madhesi e tokes
            if not any(cleaned.get(name) for name in self.LAND):
                self.add_error("agri_ha", "Enter the size of at least one type of land.")
            if not (cleaned.get("holds_owner") or cleaned.get("holds_rented") or cleaned.get("holds_temporary")):
                self.add_error("holds_owner", "Choose how the household holds the land.")

            # toka bujqesore: a shfrytezohet
            if cleaned.get("agri_ha") or cleaned.get("agri_ari"):
                self.require(cleaned, ["uses_agri_land"])
            else:
                self.clear(cleaned, ["uses_agri_land"])
            if cleaned.get("uses_agri_land") != "yes":
                self.clear(cleaned, self.USED)
        else:
            self.clear(cleaned, self.LAND + self.USED + ["holds_owner", "holds_rented", "holds_temporary", "uses_agri_land"])

        if cleaned.get("has_animals") == "yes":
            if not any(cleaned.get(name) for name in self.ANIMALS):
                self.add_error("cattle", "Enter at least one number.")
        else:
            self.clear(cleaned, self.ANIMALS)

        # shitja pyetet veq nese ka toke ose kafshe
        if cleaned.get("has_land") == "yes" or cleaned.get("has_animals") == "yes":
            self.require(cleaned, ["sold_products"])
        else:
            self.clear(cleaned, ["sold_products"])
        return cleaned


class PersonForm(StepForm):
    # gjuhet: me shume zgjedhje, ruhen si "english,german" te other_languages
    language_list = forms.MultipleChoiceField(
        choices=PersonDetails.LANGUAGES, required=False, widget=forms.CheckboxSelectMultiple(),
    )

    BIRTHS = ["gave_birth", "children_born_alive", "children_stillborn", "had_abortions", "abortions",
              "births_after_2010", "born_after_2010", "child_died", "children_died", "died_birth_month", "died_death_month"]
    MIGRATION = ["lived_elsewhere", "previous_place", "previous_municipality", "previous_settlement",
                 "previous_country", "moved_when", "move_reason"]
    EDUCATION = ["highest_education", "education_place", "education_country", "education_type",
                 "school_name", "school_profile", "can_read_write"]
    JOB = ["employment_status", "employer_name", "economic_activity", "occupation",
           "hours_last_week", "usual_hours", "workplace"]
    TRAVEL = ["transport", "work_place", "work_municipality", "work_settlement", "work_country"]
    WORK = ["worked_last_week", "temporarily_absent", "absent_reason", "looked_for_work",
            "not_looking_reason", "available_two_weeks", "commute_frequency"] + JOB + TRAVEL
    DIFFICULTIES = ["difficulty_seeing", "difficulty_hearing", "difficulty_walking",
                    "difficulty_remembering", "difficulty_self_care", "difficulty_communicating"]
    NUMBER_FIELDS = ["children_born_alive", "children_stillborn", "abortions", "born_after_2010",
                     "children_died", "hours_last_week", "usual_hours"]

    class Meta:
        model = PersonDetails
        exclude = ["member", "other_languages"]
        widgets = {
            "moved_when": forms.TextInput(attrs={"type": "month"}),
            "died_birth_month": forms.TextInput(attrs={"type": "month"}),
            "died_death_month": forms.TextInput(attrs={"type": "month"}),
        }

    def __init__(self, *args, member=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.member = member
        self.age = member.age if member else None

        radios(self, [
            "birth_place", "first_place", "marital_status", "gave_birth", "had_abortions", "births_after_2010",
            "child_died", "ethnicity", "religion", "mother_tongue", "present_census_night", "away_reason",
            "lived_elsewhere", "previous_place", "move_reason", "attending", "attending_type", "education_place",
            "education_type", "can_read_write", "worked_last_week", "temporarily_absent", "employment_status",
            "workplace", "looked_for_work", "not_looking_reason", "available_two_weeks", "commute_frequency",
            "transport", "work_place", "difficulty_onset",
        ] + self.DIFFICULTIES)
        selects(self, [
            "birth_municipality", "first_municipality", "previous_municipality", "work_municipality",
            "highest_education", "absent_reason", "income_main", "income_second",
        ])

        if self.instance.other_languages:
            self.initial["language_list"] = self.instance.other_languages.split(",")

    def place(self, cleaned, prefix):
        # ne Kosove: komuna + vendbanimi; jashte: shteti
        if cleaned.get(f"{prefix}_place") == "in_kosovo":
            self.require(cleaned, [f"{prefix}_municipality", f"{prefix}_settlement"])
            self.clear(cleaned, [f"{prefix}_country"])
        elif cleaned.get(f"{prefix}_place") == "outside":
            self.require(cleaned, [f"{prefix}_country"])
            self.clear(cleaned, [f"{prefix}_municipality", f"{prefix}_settlement"])

    def clean(self):
        cleaned = super().clean()
        age = self.age if self.age is not None else 0
        female = self.member is not None and self.member.sex == "female"

        # vendlindja, vendbanimi i pare, gjendja martesore, origjina
        self.require(cleaned, ["birth_place", "first_place", "marital_status", "ethnicity", "religion",
                               "mother_tongue", "present_census_night", "attending", "income_main"])
        self.place(cleaned, "birth")
        self.place(cleaned, "first")

        for name in ["ethnicity", "religion"]:
            if cleaned.get(name) == "other":
                self.require(cleaned, [f"{name}_other"])
            else:
                self.clear(cleaned, [f"{name}_other"])

        if cleaned.get("stateless"):
            self.clear(cleaned, ["citizenship", "citizenship_2"])
        else:
            self.require(cleaned, ["citizenship"])

        if cleaned.get("present_census_night") == "no":
            self.require(cleaned, ["away_reason"])
        else:
            self.clear(cleaned, ["away_reason"])

        # lindjet: veq grate 15+
        if female and age >= 15:
            self.require(cleaned, ["gave_birth", "had_abortions"])
            if cleaned.get("gave_birth") == "yes":
                self.require(cleaned, ["children_born_alive", "births_after_2010"])
            else:
                self.clear(cleaned, ["children_born_alive", "children_stillborn", "births_after_2010"])
            if cleaned.get("had_abortions") == "yes":
                self.require(cleaned, ["abortions"])
            else:
                self.clear(cleaned, ["abortions"])
            if cleaned.get("births_after_2010") == "yes":
                self.require(cleaned, ["born_after_2010", "child_died"])
            else:
                self.clear(cleaned, ["born_after_2010", "child_died"])
            if cleaned.get("child_died") == "yes":
                self.require(cleaned, ["children_died", "died_birth_month", "died_death_month"])
            else:
                self.clear(cleaned, ["children_died", "died_birth_month", "died_death_month"])
        else:
            self.clear(cleaned, self.BIRTHS)

        # migrimi: 1+ vjec
        if age >= 1:
            self.require(cleaned, ["lived_elsewhere"])
            if cleaned.get("lived_elsewhere") == "yes":
                self.require(cleaned, ["previous_place", "moved_when", "move_reason"])
                self.place(cleaned, "previous")
            else:
                self.clear(cleaned, self.MIGRATION[1:])
        else:
            self.clear(cleaned, self.MIGRATION)

        # arsimi
        if cleaned.get("attending") and cleaned.get("attending") not in ["nursery_none", PersonDetails.NOT_ATTENDING]:
            self.require(cleaned, ["attending_type"])
        else:
            self.clear(cleaned, ["attending_type"])

        if age >= 10:
            self.require(cleaned, ["highest_education", "can_read_write"])
            if cleaned.get("highest_education") and cleaned.get("highest_education") not in PersonDetails.NO_EDUCATION:
                self.require(cleaned, ["education_place", "education_type"])
                if cleaned.get("education_place") == "outside":
                    self.require(cleaned, ["education_country"])
                else:
                    self.clear(cleaned, ["education_country"])
            else:
                self.clear(cleaned, ["education_place", "education_country", "education_type", "school_name", "school_profile"])
        else:
            self.clear(cleaned, self.EDUCATION)

        # puna: 15+
        if age >= 15:
            self.require(cleaned, ["worked_last_week", "commute_frequency"])
            worked = cleaned.get("worked_last_week")
            did_not_work = worked == PersonDetails.DID_NOT_WORK

            if did_not_work:
                self.require(cleaned, ["temporarily_absent"])
            else:
                self.clear(cleaned, ["temporarily_absent"])

            if cleaned.get("temporarily_absent") == "yes":
                self.require(cleaned, ["absent_reason"])
            else:
                self.clear(cleaned, ["absent_reason"])

            has_job = (worked and not did_not_work) or cleaned.get("temporarily_absent") == "yes"
            if has_job:
                self.require(cleaned, self.JOB)
                self.clear(cleaned, ["looked_for_work", "not_looking_reason", "available_two_weeks"])
            else:
                self.clear(cleaned, self.JOB)
                if did_not_work and cleaned.get("temporarily_absent") == "no":
                    self.require(cleaned, ["looked_for_work", "available_two_weeks"])
                    if cleaned.get("looked_for_work") == "no":
                        self.require(cleaned, ["not_looking_reason"])
                    else:
                        self.clear(cleaned, ["not_looking_reason"])

            # udhetimi deri te puna / shkolla
            if cleaned.get("commute_frequency") and cleaned.get("commute_frequency") != PersonDetails.NOT_APPLICABLE:
                self.require(cleaned, ["transport", "work_place"])
                if cleaned.get("work_place") == "other_municipality":
                    self.require(cleaned, ["work_municipality", "work_settlement"])
                    self.clear(cleaned, ["work_country"])
                elif cleaned.get("work_place") == "outside":
                    self.require(cleaned, ["work_country"])
                    self.clear(cleaned, ["work_municipality", "work_settlement"])
                else:
                    self.clear(cleaned, ["work_municipality", "work_settlement", "work_country"])
            else:
                self.clear(cleaned, self.TRAVEL)
        else:
            self.clear(cleaned, self.WORK)

        # veshtiresite: kur jane shfaqe, veq nese ka ndonje
        if any(cleaned.get(name) not in (None, "", "none") for name in self.DIFFICULTIES):
            self.require(cleaned, ["difficulty_onset"])
        else:
            self.clear(cleaned, ["difficulty_onset"])

        return cleaned

    def save(self, commit=True):
        details = super().save(commit=False)
        details.other_languages = ",".join(self.cleaned_data.get("language_list") or [])
        if commit:
            details.save()
        return details



class WarDamageForm(StepForm):
    COUNTS = ["killed", "missing", "wounded", "imprisoned"]
    NUMBER_FIELDS = COUNTS

    class Meta:
        model = WarDamage
        exclude = ["household"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        radios(self, ["economic_damage", "damage_amount", "human_losses", "other_consequences"])
        selects(self, ["damage_municipality"])
        for name in self.COUNTS:
            self.fields[name].widget.attrs.update({"min": 0, "placeholder": "0"})
        self.fields["contact_phone"].widget.attrs["placeholder"] = "+383 44 000 000"

    def clean_contact_phone(self):
        # numri nuk osht i detyrueshem; nese shkruhet, e kontrollojme
        value = self.cleaned_data["contact_phone"].strip()
        return normalize_phone(value) if value else ""

    def clean(self):
        cleaned = super().clean()
        self.require(cleaned, ["economic_damage", "human_losses", "other_consequences"])

        if cleaned.get("economic_damage") == "yes":
            self.require(cleaned, ["damage_municipality", "damage_settlement", "damage_amount"])
        else:
            self.clear(cleaned, ["damage_municipality", "damage_settlement", "damage_amount"])

        if cleaned.get("human_losses") == "yes":
            if not any(cleaned.get(name) for name in self.COUNTS):
                self.add_error("killed", "Enter at least one number.")
        else:
            self.clear(cleaned, self.COUNTS)
        return cleaned


class WarVictimForm(forms.ModelForm):
    class Meta:
        model = WarVictim
        fields = ["full_name", "sex", "status", "date_of_birth", "date_of_event"]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "date_of_event": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        selects(self, ["sex", "status"])

    def clean(self):
        cleaned = super().clean()
        born, event = cleaned.get("date_of_birth"), cleaned.get("date_of_event")
        if born and event and event < born:
            self.add_error("date_of_event", "This date can't be before the date of birth.")
        return cleaned


WarVictimFormSet = forms.inlineformset_factory(
    WarDamage, WarVictim, form=WarVictimForm,
    extra=0, can_delete=True,
)



class AbroadForm(forms.ModelForm):
    # S1: veq pyetja Yes / No; anetaret jane ne formset
    class Meta:
        model = Household
        fields = ["has_members_abroad"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        radios(self, ["has_members_abroad"])
        self.fields["has_members_abroad"].required = True


class MemberAbroadForm(forms.ModelForm):
    class Meta:
        model = MemberAbroad
        exclude = ["household"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        selects(self, ["sex", "family_status", "reason", "visits", "employment", "education",
                       "marital_status", "property_in_kosovo"])
        self.fields["year_of_birth"].widget.attrs["placeholder"] = "1998"
        self.fields["year_left"].widget.attrs["placeholder"] = "2016"

    def clean(self):
        cleaned = super().clean()
        this_year = timezone.now().year
        born, left = cleaned.get("year_of_birth"), cleaned.get("year_left")
        if born and born > this_year:
            self.add_error("year_of_birth", "Enter a real year.")
        if left and left > this_year:
            self.add_error("year_left", "Enter a real year.")
        if born and left and left < born:
            self.add_error("year_left", "They can't have left before they were born.")
        return cleaned


class BaseAbroadFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        # nese u tha "Yes", duhet te pakten nje person
        filled = [f for f in self.forms
                  if f.cleaned_data and not (self.can_delete and self._should_delete_form(f))]
        if not filled:
            raise ValidationError("Add at least one person who lives outside Kosovo.")


MemberAbroadFormSet = forms.inlineformset_factory(
    Household, MemberAbroad, form=MemberAbroadForm, formset=BaseAbroadFormSet,
    extra=0, can_delete=True,
)


class ReviewForm(forms.Form):
    confirm = forms.BooleanField(
        label="I confirm the answers are true and complete for everyone in this household.",
        error_messages={"required": "Tick the confirmation first."},
    )

    # ---------------------------------------------------------------
from pages.logic.regjistrimi.step_service import PropertyDocument
from pages.login.forms import document_field


class DocumentsForm(forms.Form):
    # emrat e fushave jane te njejt si llojet te PropertyDocument
    certificate = document_field()
    other_ownership = document_field()
    electricity_bill = document_field()
    water_bill = document_field()
    other_address = document_field()

    def __init__(self, *args, existing_kinds=(), **kwargs):
        super().__init__(*args, **kwargs)
        # llojet qe jane ngarkuar me heret (nuk kerkohen prape)
        self.existing_kinds = set(existing_kinds)

    def clean(self):
        data = super().clean()
        chosen = {name for name in PropertyDocument.OWNERSHIP_KINDS + PropertyDocument.RESIDENCE_KINDS if data.get(name)}
        have = chosen | self.existing_kinds

        if not have & set(PropertyDocument.OWNERSHIP_KINDS):
            self.add_error("certificate", "Upload the property certificate or another official document.")
        if not have & set(PropertyDocument.RESIDENCE_KINDS):
            self.add_error("electricity_bill", "Upload at least one proof of residence.")
        return data

    def files_by_kind(self):
        return {name: self.cleaned_data.get(name) for name in PropertyDocument.OWNERSHIP_KINDS + PropertyDocument.RESIDENCE_KINDS}