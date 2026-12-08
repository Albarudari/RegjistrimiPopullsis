from django import forms

from pages.db.regjistrimi.models import Building, Dwelling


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


class BuildingForm(forms.ModelForm):
    class Meta:
        model = Building
        fields = [
            "municipality", "settlement", "street", "house_number",
            "building_type", "building_use", "dwelling_units",
            "collective_name", "collective_type", "collective_residents", "collective_households",
        ]
        widgets = {
            "building_type": forms.RadioSelect(),
            "building_use": forms.RadioSelect(),
            "dwelling_units": forms.NumberInput(attrs={"min": 1}),
            "collective_residents": forms.NumberInput(attrs={"min": 1}),
            "collective_households": forms.NumberInput(attrs={"min": 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # pa opsionin "---------" te radio butonat
        self.fields["building_type"].choices = Building.BUILDING_TYPES
        self.fields["building_use"].choices = Building.BUILDING_USES

        # keto jane te detyrueshme ne hapin 1
        for name in ["municipality", "settlement", "building_type", "building_use", "dwelling_units"]:
            self.fields[name].required = True

        self.fields["municipality"].widget.attrs["placeholder"] = "Prishtinë"
        self.fields["settlement"].widget.attrs["placeholder"] = "Prishtinë"
        self.fields["street"].widget.attrs["placeholder"] = "Rruga Xhevded Doda"
        self.fields["house_number"].widget.attrs["placeholder"] = "12"
        self.fields["collective_name"].widget.attrs["placeholder"] = "Student dormitory 1"

    def clean(self):
        cleaned = super().clean()

        if cleaned.get("building_type") == Building.COLLECTIVE:
            # banimi kolektiv i ka pyetjet C1/C2 te detyrueshme
            for name in ["collective_name", "collective_type", "collective_residents", "collective_households"]:
                if not cleaned.get(name):
                    self.add_error(name, "This is required for collective living quarters.")
        else:
            # s'jane kolektive: i fshijme pergjigjet e vjetra
            cleaned["collective_name"] = ""
            cleaned["collective_type"] = ""
            cleaned["collective_residents"] = None
            cleaned["collective_households"] = None

        return cleaned


class DwellingForm(forms.ModelForm):
    # pyetjet qe kerkohen veq kur banesa osht e banuar
    OCCUPIED_FIELDS = ["households", "rooms", "floor_area", "water_supply",
                       "electricity", "sewage", "heating", "ownership"]

    class Meta:
        model = Dwelling
        fields = [
            "dwelling_type", "usual_residence", "occupancy",
            "households", "rooms", "floor_area",
            "water_supply", "electricity", "sewage", "heating", "ownership",
        ]
        widgets = {
            "dwelling_type": forms.RadioSelect(),
            "usual_residence": forms.RadioSelect(),
            "occupancy": forms.RadioSelect(),
            "water_supply": forms.RadioSelect(),
            "electricity": forms.RadioSelect(),
            "sewage": forms.RadioSelect(),
            "heating": forms.RadioSelect(),
            "households": forms.NumberInput(attrs={"min": 1}),
            "rooms": forms.NumberInput(attrs={"min": 1, "placeholder": "4"}),
            "floor_area": forms.NumberInput(attrs={"min": 5, "placeholder": "110"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # pa opsionin "---------" te radio butonat
        self.fields["dwelling_type"].choices = Dwelling.DWELLING_TYPES
        self.fields["usual_residence"].choices = Dwelling.USUAL_RESIDENCE
        self.fields["occupancy"].choices = Dwelling.OCCUPANCY
        self.fields["water_supply"].choices = Dwelling.WATER_SUPPLY
        self.fields["electricity"].choices = Dwelling.YES_NO
        self.fields["sewage"].choices = Dwelling.SEWAGE
        self.fields["heating"].choices = Dwelling.HEATING
        self.fields["ownership"].choices = [("", "Choose...")] + Dwelling.OWNERSHIP

    def clean(self):
        cleaned = super().clean()

        if cleaned.get("occupancy") == Dwelling.OCCUPIED:
            # e banuar: pyetjet 9-16 jane te detyrueshme
            for name in self.OCCUPIED_FIELDS:
                if not cleaned.get(name):
                    self.add_error(name, "Please answer this question.")
        else:
            # e pabanuar: i fshijme pergjigjet e vjetra
            for name in self.OCCUPIED_FIELDS:
                if name in ["households", "rooms", "floor_area"]:
                    cleaned[name] = None
                else:
                    cleaned[name] = ""

        return cleaned