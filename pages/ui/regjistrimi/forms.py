from django import forms
from django.utils import timezone

from pages.db.regjistrimi.models import MUNICIPALITIES, Building, Dwelling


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