import os
import uuid
from datetime import date

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django_countries.fields import CountryField

from pages.login.models import PENDING, VERIFICATION_STATUSES, private_storage


# 38 komunat e Kosoves
MUNICIPALITIES = [
    "Deçan", "Dragash", "Ferizaj", "Fushë Kosovë", "Gjakovë", "Gjilan", "Drenas (Gllogoc)",
    "Graçanicë", "Hani i Elezit", "Istog", "Junik", "Kaçanik", "Kamenicë", "Klinë", "Kllokot",
    "Leposaviq", "Lipjan", "Malishevë", "Mamushë", "Mitrovicë e Jugut", "Mitrovicë e Veriut",
    "Novobërdë", "Obiliq", "Partesh", "Pejë", "Podujevë", "Prishtinë", "Prizren", "Rahovec",
    "Ranillug", "Shtërpcë", "Shtime", "Skënderaj", "Suharekë", "Viti", "Vushtrri",
    "Zubin Potok", "Zveçan",
]

YES_NO = [
    ("yes", "Yes"),
    ("no", "No"),
]


class Building(models.Model):
    # privat apo banim kolektiv (dorm, spital psikiatrik, jetimore, burg...)
    PRIVATE = "private"
    COLLECTIVE = "collective"
    PLACE_KINDS = [
        (PRIVATE, "Private dwelling"),
        (COLLECTIVE, "Collective living quarters"),
    ]

    # R1 1A
    RESIDENTIAL = "residential"
    NON_RESIDENTIAL = "non_residential"
    RESIDENTIAL_CHOICES = [
        (RESIDENTIAL, "Residential building"),
        (NON_RESIDENTIAL, "Non-residential building"),
    ]

    # R1 2: lloji i ndertese
    BUILDING_TYPES = [
        ("detached", "Detached house"),
        ("semi_detached", "Semi-detached house"),
        ("row", "Row of houses (3+ joined, each with its own entrance)"),
        ("apartment_block", "Apartment building / block"),
        ("other", "Other"),
    ]

    # R1 5: materiali i mureve
    WALL_OTHER = "other"
    WALL_MATERIALS = [
        ("concrete", "Concrete or reinforced concrete"),
        ("concrete_blocks", "Concrete blocks"),
        ("brick_stone", "Bricks and/or stone"),
        ("mixed", "Mixed material"),
        ("red_white_blocks", "Red and white blocks"),
        (WALL_OTHER, "Other"),
    ]

    # C1 1: lloji i banimit kolektiv
    COLLECTIVE_TYPES = [
        ("hotel", "Hotel / motel"),
        ("institution", "Institution"),
        ("camp", "Camp"),
        ("social_housing", "Social housing"),
        ("shelter", "Shelter"),
        ("other", "Other"),
    ]

    # C1 2: pronesia e ndertese
    COLLECTIVE_OWNERSHIP = [
        ("state", "State (e.g. public health institutions)"),
        ("private", "Private"),
        ("other", "Other"),
    ]

    # C1 8: lloji i institucionit (4 te paret: dorm, spital psikiatrik, jetimore, burg)
    INSTITUTION_TYPES = [
        ("dormitory", "Student dormitory"),
        ("psychiatric", "Psychiatric hospital, home for people with disabilities"),
        ("orphanage", "Orphanage, children's home"),
        ("prison", "Prison, correctional home"),
        ("hospital", "Hospital, sanatorium, care home"),
        ("elderly", "Home for the elderly"),
        ("barracks", "Military and police barracks"),
        ("monastery", "Monastery"),
        ("workers", "Workers' housing"),
        ("refugee_camp", "Refugee camp"),
        ("other", "Other (incl. welfare housing, e.g. for homeless people)"),
    ]

    # draft deri sa te dergohet krejt formulari
    DRAFT = "draft"
    SUBMITTED = "submitted"
    STATUSES = [
        (DRAFT, "In progress"),
        (SUBMITTED, "Submitted"),
    ]

    # PROTECT: s'munet me fshi userin nese ka regjistrime
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="buildings")
    reference_number = models.CharField("Reference number", max_length=20, unique=True, null=True, blank=True, editable=False)
    status = models.CharField(max_length=20, choices=STATUSES, default=DRAFT)
    submitted_at = models.DateTimeField("Submitted at", null=True, blank=True)

    # kur i ka konfirmu te dhenat personale (hapi Documents)
    details_confirmed_at = models.DateTimeField(null=True, blank=True)

    # verifikimi i dokumenteve: pronesia dhe vendbanimi, secili me statusin e vet
    ownership_status = models.CharField(max_length=10, choices=VERIFICATION_STATUSES, default=PENDING)
    ownership_reason = models.TextField(blank=True)
    ownership_checked_at = models.DateTimeField(null=True, blank=True)
    ownership_checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )
    residence_status = models.CharField(max_length=10, choices=VERIFICATION_STATUSES, default=PENDING)
    residence_reason = models.TextField(blank=True)
    residence_checked_at = models.DateTimeField(null=True, blank=True)
    residence_checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )

    # adresa (vjen prej Google, useri munet me rregullu)
    address = models.CharField("Address from the map", max_length=255, blank=True)
    municipality = models.CharField("Municipality", max_length=50, choices=[(m, m) for m in MUNICIPALITIES], blank=True)
    settlement = models.CharField("Settlement", max_length=100, blank=True)
    street = models.CharField("Street", max_length=150, blank=True)
    house_number = models.CharField("Building no.", max_length=10, blank=True)
    entrance_number = models.CharField("Entrance no.", max_length=10, blank=True)
    dwelling_number = models.CharField("Dwelling / house no.", max_length=10, blank=True)

    # lokacioni prej pinit
    latitude = models.DecimalField(max_digits=9, decimal_places=6,
                                   validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6,
                                    validators=[MinValueValidator(-180), MaxValueValidator(180)])
    pin_moved = models.BooleanField("Pin moved manually", default=False)

    # privat apo kolektiv (bosh deri sa useri e plotson hapin 1)
    place_kind = models.CharField("What kind of place is this?", max_length=20, choices=PLACE_KINDS, blank=True)

    # --- ndertesa private (R1 1A-8) ---
    is_residential = models.CharField("Is it a residential building?", max_length=20, choices=RESIDENTIAL_CHOICES, blank=True)
    building_type = models.CharField("Type of building", max_length=20, choices=BUILDING_TYPES, blank=True)
    legalised = models.CharField("Is the house / dwelling legalised?", max_length=3, choices=YES_NO, blank=True)
    dwellings_owned = models.PositiveSmallIntegerField("Dwellings you own in Kosovo", null=True, blank=True,
                                                       validators=[MaxValueValidator(100)])
    year_built = models.PositiveSmallIntegerField("Year the building was built", null=True, blank=True)
    floors = models.PositiveSmallIntegerField("Number of floors", null=True, blank=True,
                                              validators=[MinValueValidator(1), MaxValueValidator(100)])
    wall_material = models.CharField("Material of the outside walls", max_length=20, choices=WALL_MATERIALS, blank=True)
    wall_material_other = models.CharField("Other material", max_length=100, blank=True)
    has_insulation = models.BooleanField("Insulation", default=False)
    has_facade = models.BooleanField("Facade", default=False)
    has_basement = models.BooleanField("Basement", default=False)
    has_garage = models.BooleanField("Garage", default=False)
    has_solar_panels = models.BooleanField("Solar panels", default=False)
    has_lift = models.CharField("Does the building have a lift?", max_length=3, choices=YES_NO, blank=True)

    # privat edhe kolektiv (R1 8, C1 3)
    has_ramp = models.CharField("Access for people with disabilities, incl. a ramp?", max_length=3, choices=YES_NO, blank=True)

    # --- banim kolektiv (C1) ---
    collective_type = models.CharField("Type of collective living quarters", max_length=20, choices=COLLECTIVE_TYPES, blank=True)
    collective_ownership = models.CharField("Ownership of the building", max_length=20, choices=COLLECTIVE_OWNERSHIP, blank=True)
    collective_buildings = models.PositiveSmallIntegerField("Number of buildings at the site", null=True, blank=True)
    private_households = models.PositiveSmallIntegerField("Private households living here permanently", null=True, blank=True)
    private_household_members = models.PositiveSmallIntegerField("Members of those private households", null=True, blank=True)
    has_institutional = models.CharField("Is there any institutional / collective household here?", max_length=3, choices=YES_NO, blank=True)
    # p.sh. "dormitory,prison" (me shume zgjedhje, te ndame me presje)
    institution_types = models.CharField("Type of institutional household", max_length=255, blank=True)
    institutional_households = models.PositiveSmallIntegerField("How many institutional households", null=True, blank=True)
    institutional_residents = models.PositiveIntegerField("Total usual residents in them", null=True, blank=True)
    temporarily_present = models.PositiveIntegerField("Total temporarily present", null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.reference_number or self.address


class Dwelling(models.Model):
    # R1 1: lloji i baneses
    HOMELESS = "homeless"
    DWELLING_TYPES = [
        ("conventional", "Conventional dwelling / house"),
        ("other_unit", "Other housing unit with at least one usual resident (former shop, tent…)"),
        (HOMELESS, "Homeless (notify the supervisor)"),
    ]

    # R1 9: si shfrytezohet banesa
    USAGES = [
        ("usual_residents", "Used by one or more usual residents"),
        ("not_covered", "Used by residents not covered by the census (diplomatic staff…)"),
        ("temporary", "Used temporarily or as a secondary home (holidays, seasonal work…)"),
        ("business", "Used for business (law office, doctor's practice…)"),
        ("unoccupied", "Unoccupied (for sale, rent, demolition…)"),
        ("same_household", "Another separate dwelling used by the same household"),
        ("unoccupied_abroad", "Unoccupied (owners live abroad)"),
    ]
    # veq keto dy vazhdojne me pyetjet tjera; te tjerat e mbyllin intervisten
    LIVED_IN = ["usual_residents", "same_household"]

    # R1 14
    WATER_SUPPLY = [
        ("public", "Public water service"),
        ("other_sources", "Other sources"),
        ("in_building", "Inside the building but outside the dwelling"),
        ("outside_building", "Outside the building"),
        ("none", "No water supply"),
    ]
    # R1 15
    TOILETS = [
        ("inside", "Inside the dwelling"),
        ("in_building", "Outside the dwelling, but in the building"),
        ("outside_building", "Outside the building"),
        ("none", "No flush toilet"),
    ]
    # R1 16
    BATHROOMS = [
        ("with", "With a fixed shower or bathtub"),
        ("without", "Without a fixed shower or bathtub"),
    ]
    # R1 17
    SEWAGE = [
        ("public", "Sewer connected to the public system"),
        ("private", "Sewer connected to a private system"),
        ("other", "Other (canal, septic pit, river…)"),
        ("none", "No sewage system"),
    ]
    # R1 18
    KITCHENS = [
        ("kitchen", "Kitchen"),
        ("kitchenette", "Kitchenette"),
        ("other_room", "Cooking equipment in another room"),
        ("none", "No kitchen or cooking equipment"),
    ]
    # R1 19
    NO_HEATING = "none"
    HEATING = [
        ("public_central", "Central heating from the public system"),
        ("own_central", "Central heating installed in the building or dwelling"),
        ("stove", "Stove"),
        ("inverter", "Inverter (air heat pump)"),
        ("fireplace", "Fireplace"),
        ("electric", "Portable electric heater"),
        ("other", "Other"),
        (NO_HEATING, "No heating"),
    ]
    # R1 20
    HEATING_ENERGY = [
        ("wood", "Wood"),
        ("oil", "Oil, fuel oil"),
        ("gas", "Gas"),
        ("electricity", "Electricity"),
        ("coal", "Coal"),
        ("pellets", "Pellets"),
        ("briquettes", "Briquettes"),
        ("solar", "Solar energy"),
        ("geothermal", "Geothermal energy"),
        ("inverter", "Inverter (air heat pump)"),
        ("other", "Other"),
    ]

    # nje banese per regjistrim (banesa e userit ne kete ndertese)
    building = models.OneToOneField(Building, on_delete=models.CASCADE, related_name="dwelling")

    # R1 1 dhe 9 (gjithmone)
    dwelling_type = models.CharField("Type of dwelling / house", max_length=20, choices=DWELLING_TYPES, blank=True)
    usage = models.CharField("How is the dwelling used?", max_length=20, choices=USAGES, blank=True)

    # R1 10-13 (veq nese ka banore te zakonshem)
    households = models.PositiveSmallIntegerField("Households in the dwelling", null=True, blank=True,
                                                  validators=[MinValueValidator(1), MaxValueValidator(20)])
    usual_residents = models.PositiveSmallIntegerField("Usual residents in the dwelling", null=True, blank=True,
                                                       validators=[MinValueValidator(1), MaxValueValidator(100)])
    rooms = models.PositiveSmallIntegerField("Number of rooms", null=True, blank=True,
                                             validators=[MinValueValidator(1), MaxValueValidator(50)])
    floor_area = models.PositiveIntegerField("Total floor area (m²)", null=True, blank=True,
                                             validators=[MinValueValidator(5), MaxValueValidator(2000)])
    has_business_rooms = models.CharField("Rooms used mainly for business?", max_length=3, choices=YES_NO, blank=True)
    business_rooms = models.PositiveSmallIntegerField("Business rooms", null=True, blank=True,
                                                      validators=[MinValueValidator(1), MaxValueValidator(50)])
    business_area = models.PositiveIntegerField("Their floor area (m²)", null=True, blank=True,
                                                validators=[MaxValueValidator(2000)])

    # R1 14-20
    water_supply = models.CharField("Main water supply", max_length=20, choices=WATER_SUPPLY, blank=True)
    toilet = models.CharField("Flush toilet", max_length=20, choices=TOILETS, blank=True)
    bathroom = models.CharField("Bathroom", max_length=10, choices=BATHROOMS, blank=True)
    sewage = models.CharField("Waste water (sewage)", max_length=10, choices=SEWAGE, blank=True)
    kitchen = models.CharField("Kitchen", max_length=20, choices=KITCHENS, blank=True)
    heating = models.CharField("Main heating system", max_length=20, choices=HEATING, blank=True)
    heating_energy = models.CharField("Main energy used for heating", max_length=20, choices=HEATING_ENERGY, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    @property
    def ends_interview(self):
        # i pastrehe, ose banese pa banore te zakonshem: s'ka hapa tjere
        return self.dwelling_type == self.HOMELESS or (bool(self.usage) and self.usage not in self.LIVED_IN)

    def __str__(self):
        return f"Dwelling of {self.building}"


SEXES = [
    ("male", "Male"),
    ("female", "Female"),
]

# arsyet e mungeses / te pranise se perkohshme
REASONS = [
    ("employment", "Employment"),
    ("education", "Education"),
    ("family", "Family"),
    ("health", "Health"),
    ("other", "Other"),
]


class Household(models.Model):
    # R2 1: pronesia e baneses
    OWNERSHIP = [
        ("private", "Private ownership"),
        ("co_ownership", "Co-ownership"),
        ("public", "Public ownership"),
        ("other", "Other"),
    ]
    TV_TYPES = [
        ("terrestrial", "Terrestrial"),
        ("cable", "Cable"),
        ("iptv", "IPTV"),
    ]
    INTERNET_TYPES = [
        ("cable", "Cable"),
        ("other", "Other"),
    ]

    # R2 2: pajisjet (emri i fushes, teksti ne faqe)
    AMENITIES = [
        ("has_tv", "TV set"),
        ("has_fridge", "Fridge"),
        ("has_washing_machine", "Washing machine"),
        ("has_dishwasher", "Dishwasher"),
        ("has_boiler", "Electric boiler"),
        ("has_landline", "Landline phone"),
        ("has_mobile", "Mobile phone"),
        ("has_microwave", "Microwave"),
        ("has_air_conditioner", "Air conditioner"),
        ("has_dryer", "Tumble dryer"),
        ("has_freezer", "Freezer"),
        ("has_computer", "Computer / laptop"),
        ("has_solar_panel", "Solar panel"),
        ("has_internet", "Internet connection"),
        ("has_car", "Car (owned or available)"),
        ("has_van", "Van (owned or available)"),
        ("has_parking", "Parking / garage available"),
    ]

    # nje banese munet me pas disa ekonomi familjare (Dwelling 1..* Household)
    dwelling = models.ForeignKey(Dwelling, on_delete=models.CASCADE, related_name="household_records")

    # S1: a ka anetare qe jetojne jashte Kosoves
    has_members_abroad = models.CharField("Does anyone from your household now live outside Kosovo?", max_length=3, choices=YES_NO, blank=True)

    # Lista 2: a ka vizitore
    has_visitors = models.CharField("Are there any visitors staying in the household?", max_length=3, choices=YES_NO, blank=True)

    # R2 1: pronesia dhe pronari
    ownership = models.CharField("Ownership of the dwelling", max_length=20, choices=OWNERSHIP, blank=True)
    owner_first_name = models.CharField("Owner: first name", max_length=150, blank=True)
    owner_last_name = models.CharField("Owner: last name", max_length=150, blank=True)
    owner_sex = models.CharField("Owner: sex", max_length=10, choices=SEXES, blank=True)

    # R2 2: pajisjet (Yes / No)
    has_tv = models.CharField("TV set", max_length=3, choices=YES_NO, blank=True)
    tv_type = models.CharField("Type of TV signal", max_length=20, choices=TV_TYPES, blank=True)
    has_fridge = models.CharField("Fridge", max_length=3, choices=YES_NO, blank=True)
    has_washing_machine = models.CharField("Washing machine", max_length=3, choices=YES_NO, blank=True)
    has_dishwasher = models.CharField("Dishwasher", max_length=3, choices=YES_NO, blank=True)
    has_boiler = models.CharField("Electric boiler", max_length=3, choices=YES_NO, blank=True)
    has_landline = models.CharField("Landline phone", max_length=3, choices=YES_NO, blank=True)
    has_mobile = models.CharField("Mobile phone", max_length=3, choices=YES_NO, blank=True)
    has_microwave = models.CharField("Microwave", max_length=3, choices=YES_NO, blank=True)
    has_air_conditioner = models.CharField("Air conditioner", max_length=3, choices=YES_NO, blank=True)
    has_dryer = models.CharField("Tumble dryer", max_length=3, choices=YES_NO, blank=True)
    has_freezer = models.CharField("Freezer", max_length=3, choices=YES_NO, blank=True)
    has_computer = models.CharField("Computer / laptop", max_length=3, choices=YES_NO, blank=True)
    has_solar_panel = models.CharField("Solar panel", max_length=3, choices=YES_NO, blank=True)
    has_internet = models.CharField("Internet connection", max_length=3, choices=YES_NO, blank=True)
    internet_type = models.CharField("Type of connection", max_length=20, choices=INTERNET_TYPES, blank=True)
    has_car = models.CharField("Car (owned or available)", max_length=3, choices=YES_NO, blank=True)
    has_van = models.CharField("Van (owned or available)", max_length=3, choices=YES_NO, blank=True)
    has_parking = models.CharField("Parking / garage available", max_length=3, choices=YES_NO, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Household in {self.dwelling.building}"


class Member(models.Model):
    # Lista 1: anetaret e ekonomise familjare (banoret e zakonshem)
    HEAD = "01"
    RELATIONS = [
        (HEAD, "Head of household"),
        ("02", "Husband/wife (civil marriage)"),
        ("03", "Husband/wife (no civil marriage)"),
        ("04", "Partner"),
        ("05", "Son/daughter"),
        ("06", "Son-/daughter-in-law"),
        ("07", "Father/mother"),
        ("08", "Father-/mother-in-law"),
        ("09", "Brother/sister"),
        ("10", "Grandchild / nephew / niece"),
        ("11", "Other relative (grandparent, uncle, aunt, in-laws…)"),
        ("12", "Other relation (step-parent, stepchild…)"),
        ("13", "Not related"),
    ]
    FAMILY_STATUSES = [
        ("01", "Spouse (civil marriage)"),
        ("02", "Spouse (no civil marriage)"),
        ("03", "Cohabiting partner"),
        ("04", "Single parent, no partner in the family"),
        ("05", "Single parent, partner lives abroad"),
        ("06", "Child of both parents"),
        ("07", "Child of the male partner"),
        ("08", "Child of the female partner"),
        ("09", "Child of a single parent"),
        ("10", "Not part of any family"),
    ]
    ABSENT = "absent"
    PRESENCE = [
        ("present", "Present"),
        (ABSENT, "Absent"),
    ]

    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name="members")
    first_name = models.CharField("First name", max_length=150)
    last_name = models.CharField("Last name", max_length=150)
    parent_name = models.CharField("Name of one parent", max_length=150, blank=True)
    personal_id = models.CharField(
        "Personal number", max_length=10, blank=True,
        validators=[RegexValidator(r"^\d{10}$", "Personal number must have exactly 10 digits.")],
    )
    sex = models.CharField("Sex", max_length=10, choices=SEXES)
    date_of_birth = models.DateField("Date of birth")
    relation = models.CharField("Relation to the head", max_length=2, choices=RELATIONS)
    family_number = models.PositiveSmallIntegerField("Family no.", default=1,
                                                     validators=[MinValueValidator(1), MaxValueValidator(20)])
    family_status = models.CharField("Family status", max_length=2, choices=FAMILY_STATUSES)
    presence = models.CharField("Member is", max_length=10, choices=PRESENCE, default="present")
    absence_reason = models.CharField("Reason for absence", max_length=20, choices=REASONS, blank=True)

    class Meta:
        ordering = ["id"]

    @property
    def age(self):
        # mosha sot, prej dates se lindjes
        if not self.date_of_birth:
            return None
        today = date.today()
        born = self.date_of_birth
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class TemporaryResident(models.Model):
    # Lista 2: te pranishem perkohesisht (vizitore)
    IN_KOSOVO = "in_kosovo"
    OUTSIDE = "outside"
    RESIDENCE = [
        (IN_KOSOVO, "In Kosovo"),
        (OUTSIDE, "Outside Kosovo"),
    ]

    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name="visitors")
    first_name = models.CharField("First name", max_length=150)
    last_name = models.CharField("Last name", max_length=150)
    parent_name = models.CharField("Name of one parent", max_length=150, blank=True)
    sex = models.CharField("Sex", max_length=10, choices=SEXES)
    date_of_birth = models.DateField("Date of birth")
    residence = models.CharField("Usual residence", max_length=20, choices=RESIDENCE)
    municipality = models.CharField("Municipality", max_length=50, choices=[(m, m) for m in MUNICIPALITIES], blank=True)
    settlement = models.CharField("Settlement", max_length=100, blank=True)
    country = CountryField("Country", blank=True)
    reason = models.CharField("Reason for staying here", max_length=20, choices=REASONS)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


def ha_field(label):
    # hektare (numer i plote)
    return models.PositiveIntegerField(label, null=True, blank=True, validators=[MaxValueValidator(100000)])


def ari_field(label):
    # ari: 0-99 (100 ari = 1 ha)
    return models.PositiveSmallIntegerField(label, null=True, blank=True, validators=[MaxValueValidator(99)])


class Agriculture(models.Model):
    # R2 3-7: toka dhe kafshet e ekonomise familjare
    household = models.OneToOneField(Household, on_delete=models.CASCADE, related_name="agriculture")

    # R2 3-4: toka ne dispozicion
    has_land = models.CharField("Does the household have land available in Kosovo?", max_length=3, choices=YES_NO, blank=True)
    agri_ha = ha_field("Agricultural land (ha)")
    agri_ari = ari_field("Agricultural land (ari)")
    forest_ha = ha_field("Forest land (ha)")
    forest_ari = ari_field("Forest land (ari)")
    other_ha = ha_field("Other land (ha)")
    other_ari = ari_field("Other land (ari)")
    holds_owner = models.BooleanField("Owner", default=False)
    holds_rented = models.BooleanField("Rented", default=False)
    holds_temporary = models.BooleanField("Temporary use", default=False)

    # R2 4A-4B: toka bujqesore qe shfrytezohet
    uses_agri_land = models.CharField("Do you use the agricultural land?", max_length=3, choices=YES_NO, blank=True)
    arable_ha = ha_field("Arable land, fields (ha)")
    arable_ari = ari_field("Arable land, fields (ari)")
    orchards_ha = ha_field("Orchards (ha)")
    orchards_ari = ari_field("Orchards (ari)")
    vineyards_ha = ha_field("Vineyards (ha)")
    vineyards_ari = ari_field("Vineyards (ari)")
    nurseries_ha = ha_field("Nurseries (ha)")
    nurseries_ari = ari_field("Nurseries (ari)")
    meadows_ha = ha_field("Meadows and pastures (ha)")
    meadows_ari = ari_field("Meadows and pastures (ari)")
    gardens_ha = ha_field("Gardens (ha)")
    gardens_ari = ari_field("Gardens (ari)")
    fish_ha = ha_field("Fish pond area (ha)")
    fish_ari = ari_field("Fish pond area (ari)")
    mushrooms_ha = ha_field("Mushroom growing area (ha)")
    mushrooms_ari = ari_field("Mushroom growing area (ari)")

    # R2 5-6: kafshet
    has_animals = models.CharField("Does the household keep livestock, poultry or bees?", max_length=3, choices=YES_NO, blank=True)
    cattle = models.PositiveIntegerField("Cattle in total", null=True, blank=True)
    dairy_cows = models.PositiveIntegerField("of which dairy cows", null=True, blank=True)
    sheep = models.PositiveIntegerField("Sheep that have lambed", null=True, blank=True)
    goats = models.PositiveIntegerField("Goats that have kidded", null=True, blank=True)
    pigs = models.PositiveIntegerField("Pigs", null=True, blank=True)
    equines = models.PositiveIntegerField("Horses, donkeys, mules", null=True, blank=True)
    poultry = models.PositiveIntegerField("Poultry (hens, ducks, geese…)", null=True, blank=True)
    beehives = models.PositiveIntegerField("Beehives", null=True, blank=True)

    # R2 7
    sold_products = models.CharField("Did the household sell its own farm or livestock products in the last 12 months?",
                                     max_length=3, choices=YES_NO, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Agriculture of {self.household}"


# pjesa e vendit: ne Kosove apo jashte
PLACE = [
    ("in_kosovo", "In Kosovo"),
    ("outside", "Outside Kosovo"),
]
MUNICIPALITY_CHOICES = [(m, m) for m in MUNICIPALITIES]
MONTH_VALIDATOR = RegexValidator(r"^\d{4}-\d{2}$", "Use the format YYYY-MM.")
DIFFICULTY = [
    ("none", "No difficulty"),
    ("some", "Some"),
    ("a_lot", "A lot"),
    ("cannot", "Cannot do it at all"),
]
INCOME = [
    ("work", "Work (incl. own land or family business)"),
    ("property", "Property or investments (rent, interest…)"),
    ("pension", "Pension"),
    ("remittances", "Money sent from abroad"),
    ("scholarship", "Scholarship"),
    ("social", "Social assistance and benefits"),
    ("supported", "Supported by other people (not from abroad)"),
    ("securities", "Securities / shares"),
    ("other", "Other sources"),
]


class PersonDetails(models.Model):
    # R3: pyetjet per secilin anetar te Listes 1
    MARITAL = [
        ("never", "Never married"),
        ("married_civil", "Married (civil marriage)"),
        ("married_no_civil", "Married (no civil marriage)"),
        ("cohabiting", "Cohabiting"),
        ("separated", "Separated, but legally married"),
        ("widowed", "Widowed"),
        ("divorced", "Divorced"),
    ]
    ETHNICITY = [
        ("albanian", "Albanian"), ("serb", "Serb"), ("bosniak", "Bosniak"), ("turkish", "Turkish"),
        ("roma", "Roma"), ("ashkali", "Ashkali"), ("egyptian", "Egyptian"), ("gorani", "Gorani"),
        ("other", "Other"), ("no_answer", "Prefer not to answer"),
    ]
    RELIGION = [
        ("islam", "Islam"), ("catholic", "Catholic"), ("orthodox", "Orthodox"),
        ("other", "Other"), ("none", "No religion"), ("no_answer", "Prefer not to answer"),
    ]
    LANGUAGES = [
        ("albanian", "Albanian"), ("serbian", "Serbian"), ("bosnian", "Bosnian"), ("turkish", "Turkish"),
        ("romani", "Romani"), ("sign", "Sign language"), ("english", "English"), ("german", "German"),
        ("french", "French"), ("other", "Other"),
    ]
    MOTHER_TONGUE = LANGUAGES[:6] + [("other", "Other")]
    MOVE_REASONS = [
        ("employment", "Employment"), ("education", "Education / training"), ("family", "Family"),
        ("health", "Health"), ("living_conditions", "Better living conditions"),
        ("war", "Because of the 1998/1999 war"), ("other", "Other"),
    ]
    NOT_ATTENDING = "not_attending"
    ATTENDING = [
        ("nursery_none", "Not attending nursery (age 0–3)"),
        ("kindergarten", "Kindergarten (age 0–4)"),
        ("pre_primary", "Pre-primary (age 5)"),
        ("primary", "Primary (grades 1–5)"),
        ("lower_secondary", "Lower secondary (grades 6–9)"),
        ("gymnasium", "Upper secondary / gymnasium (grades 10–12/13)"),
        ("vocational", "Upper secondary / vocational (grades 10–12/13)"),
        ("bachelor", "Bachelor or equivalent"),
        ("master", "Master or equivalent"),
        ("doctorate", "Doctorate"),
        (NOT_ATTENDING, "Not attending school"),
    ]
    EDUCATION_TYPES = [
        ("public", "Public"), ("private", "Private"), ("public_private", "Public-private"),
    ]
    NO_EDUCATION = ["none", "not_completed"]
    HIGHEST_EDUCATION = [
        ("none", "No formal education"),
        ("not_completed", "No completed level"),
        ("primary_4_old", "Primary (4 grades, old system)"),
        ("primary_5_new", "Primary (5 grades, new system)"),
        ("lower_8_old", "Lower secondary (8 grades, old system)"),
        ("lower_9_new", "Lower secondary (9 grades, new system)"),
        ("upper_old", "Upper secondary (old system)"),
        ("gymnasium_new", "Upper secondary / gymnasium (new system)"),
        ("vocational_new", "Upper secondary / vocational (new system)"),
        ("higher_school", "Higher school"),
        ("faculty", "Faculty"),
        ("bachelor", "Bachelor"),
        ("master", "Master"),
        ("doctorate", "Doctorate"),
        ("other", "Other"),
    ]
    DID_NOT_WORK = "no"
    WORKED = [
        ("paid", "Yes, work for pay"),
        ("own_business", "Yes, in my own or family business, or freelance"),
        ("casual", "Yes, casual work for pay or benefit"),
        ("farm_sale", "Yes, on a farm where at least part is sold or exchanged"),
        ("farm_own", "Yes, on a farm where everything is for own use"),
        (DID_NOT_WORK, "No, I did not work even one hour"),
    ]
    ABSENT_REASONS = [
        ("sick", "Sick leave"), ("holidays", "Public holidays or annual leave"), ("maternity", "Maternity leave"),
        ("training", "Education or training leave"), ("caring", "Caring for others, other personal absence"),
        ("strike", "Strike or factory closure"), ("reduced", "Reduced economic activity"),
        ("suspension", "Temporary lack of work or suspension"), ("other", "Other absence"),
    ]
    EMPLOYMENT_STATUS = [
        ("employee", "Employee with a salary"),
        ("employer", "Employer with paid employees"),
        ("self_employed", "Self-employed without paid employees"),
        ("family_worker", "Unpaid worker in a family business"),
    ]
    WORKPLACES = [
        ("regular", "A regular workplace"), ("home", "Mainly at home"), ("none", "No regular workplace"),
    ]
    NOT_LOOKING = [
        ("no_jobs", "Thinks no work is available"), ("student", "Pupil or student"), ("pensioner", "Pensioner"),
        ("homemaker", "Homemaker"), ("unable", "Unable to work"), ("seasonal", "Seasonal worker"),
        ("not_want", "Doesn't want to"), ("other", "Other reasons"),
    ]
    NOT_APPLICABLE = "not_applicable"
    COMMUTE = [
        ("daily", "Every day"), ("weekly_1_4", "1–4 times a week"), ("weekly", "Every week"),
        ("monthly", "Every month"), (NOT_APPLICABLE, "Not applicable (not working or studying)"),
    ]
    TRANSPORT = [
        ("walking", "Walking"), ("bus", "Bus"), ("car_driver", "Car, as driver"), ("car_passenger", "Car, as passenger"),
        ("motorbike", "Motorbike"), ("bicycle", "Bicycle"), ("minibus", "Minibus"), ("van", "Van (kombi)"),
        ("taxi", "Taxi"), ("train", "Train"), ("tractor", "Tractor"), ("animal", "Animal"),
        ("e_scooter", "E-scooter"), ("other", "Other"),
    ]
    WORK_PLACES = [
        ("same_municipality", "In Kosovo, in my municipality"),
        ("other_municipality", "In Kosovo, in another municipality"),
        ("outside", "Outside Kosovo"),
    ]
    ONSET = [
        ("birth", "At birth"), ("before_5", "Before age 5"), ("5_14", "Age 5–14"), ("15_29", "Age 15–29"),
        ("30_49", "Age 30–49"), ("50_69", "Age 50–69"), ("after_70", "After age 70"), ("unknown", "Don't know"),
    ]

    member = models.OneToOneField(Member, on_delete=models.CASCADE, related_name="details")

    # R3 4-5: vendlindja, vendbanimi i pare, gjendja martesore
    birth_place = models.CharField("Place of birth", max_length=10, choices=PLACE, blank=True)
    birth_municipality = models.CharField("Municipality", max_length=50, choices=MUNICIPALITY_CHOICES, blank=True)
    birth_settlement = models.CharField("Settlement", max_length=100, blank=True)
    birth_country = CountryField("Country", blank=True)
    first_place = models.CharField("First usual residence", max_length=10, choices=PLACE, blank=True)
    first_municipality = models.CharField("Municipality", max_length=50, choices=MUNICIPALITY_CHOICES, blank=True)
    first_settlement = models.CharField("Settlement", max_length=100, blank=True)
    first_country = CountryField("Country", blank=True)
    marital_status = models.CharField("Marital status", max_length=20, choices=MARITAL, blank=True)

    # R3 6-8: lindjet (veq grate 15+)
    gave_birth = models.CharField("Have you given birth to children?", max_length=3, choices=YES_NO, blank=True)
    children_born_alive = models.PositiveSmallIntegerField("Number of children born alive", null=True, blank=True)
    children_stillborn = models.PositiveSmallIntegerField("Number of children stillborn", null=True, blank=True)
    had_abortions = models.CharField("Have you had abortions during your life?", max_length=3, choices=YES_NO, blank=True)
    abortions = models.PositiveSmallIntegerField("Number of abortions", null=True, blank=True)
    births_after_2010 = models.CharField("Have you given birth to live children after 2010?", max_length=3, choices=YES_NO, blank=True)
    born_after_2010 = models.PositiveSmallIntegerField("Number born alive after 2010", null=True, blank=True)
    child_died = models.CharField("Of the children born alive after 2010, has any died?", max_length=3, choices=YES_NO, blank=True)
    children_died = models.PositiveSmallIntegerField("Number who died", null=True, blank=True)
    died_birth_month = models.CharField("Month and year of birth", max_length=7, blank=True, validators=[MONTH_VALIDATOR])
    died_death_month = models.CharField("Month and year of death", max_length=7, blank=True, validators=[MONTH_VALIDATOR])

    # R3 9-13: etnia, feja, gjuha, shtetesia
    ethnicity = models.CharField("Ethnicity", max_length=20, choices=ETHNICITY, blank=True)
    ethnicity_other = models.CharField("Specify", max_length=100, blank=True)
    religion = models.CharField("Religion", max_length=20, choices=RELIGION, blank=True)
    religion_other = models.CharField("Specify", max_length=100, blank=True)
    mother_tongue = models.CharField("Mother tongue", max_length=20, choices=MOTHER_TONGUE, blank=True)
    # p.sh. "english,german" (me shume zgjedhje, te ndame me presje)
    other_languages = models.CharField("Other languages you can speak", max_length=200, blank=True)
    citizenship = CountryField("Citizenship", blank=True)
    citizenship_2 = CountryField("Second citizenship (if dual)", blank=True)
    stateless = models.BooleanField("Stateless", default=False)

    # R3 14-19: prania dhe migrimi
    present_census_night = models.CharField("Were you at your usual residence at midnight on census day?", max_length=3, choices=YES_NO, blank=True)
    away_reason = models.CharField("Main reason you were away", max_length=20, choices=REASONS, blank=True)
    lived_elsewhere = models.CharField("Have you ever lived in another usual residence?", max_length=3, choices=YES_NO, blank=True)
    previous_place = models.CharField("Previous usual residence", max_length=10, choices=PLACE, blank=True)
    previous_municipality = models.CharField("Municipality", max_length=50, choices=MUNICIPALITY_CHOICES, blank=True)
    previous_settlement = models.CharField("Settlement", max_length=100, blank=True)
    previous_country = CountryField("Country", blank=True)
    moved_when = models.CharField("When did you last move to your current residence?", max_length=7, blank=True, validators=[MONTH_VALIDATOR])
    move_reason = models.CharField("Main reason for moving", max_length=20, choices=MOVE_REASONS, blank=True)

    # R3 20-23: arsimi
    attending = models.CharField("What are you attending now?", max_length=20, choices=ATTENDING, blank=True)
    attending_type = models.CharField("You are attending", max_length=20, choices=EDUCATION_TYPES, blank=True)
    highest_education = models.CharField("Highest level of education completed", max_length=20, choices=HIGHEST_EDUCATION, blank=True)
    education_place = models.CharField("Where did you complete it?", max_length=10, choices=PLACE, blank=True)
    education_country = CountryField("Country", blank=True)
    education_type = models.CharField("Type", max_length=20, choices=EDUCATION_TYPES, blank=True)
    school_name = models.CharField("Secondary school / university", max_length=200, blank=True)
    school_profile = models.CharField("Profile / field", max_length=200, blank=True)
    can_read_write = models.CharField("Can you read and write?", max_length=3, choices=YES_NO, blank=True)

    # R3 24-39: puna (15+)
    worked_last_week = models.CharField("In the week before census day, did you do any work, even for one hour?", max_length=20, choices=WORKED, blank=True)
    temporarily_absent = models.CharField("Do you have a job or business you were temporarily away from?", max_length=3, choices=YES_NO, blank=True)
    absent_reason = models.CharField("Why weren't you working that week?", max_length=20, choices=ABSENT_REASONS, blank=True)
    employment_status = models.CharField("In your main job, you are", max_length=20, choices=EMPLOYMENT_STATUS, blank=True)
    employer_name = models.CharField("Full name of the firm / institution / organisation", max_length=200, blank=True)
    economic_activity = models.CharField("Its main economic activity", max_length=200, blank=True)
    occupation = models.CharField("Your occupation in the main job", max_length=200, blank=True)
    hours_last_week = models.PositiveSmallIntegerField("Hours worked in the main job that week", null=True, blank=True, validators=[MaxValueValidator(168)])
    usual_hours = models.PositiveSmallIntegerField("Usual hours per week in the main job", null=True, blank=True, validators=[MaxValueValidator(168)])
    workplace = models.CharField("Your workplace is", max_length=20, choices=WORKPLACES, blank=True)
    looked_for_work = models.CharField("Did you take any concrete step to look for paid work in the last 4 weeks?", max_length=3, choices=YES_NO, blank=True)
    not_looking_reason = models.CharField("Main reason you haven't looked for work", max_length=20, choices=NOT_LOOKING, blank=True)
    available_two_weeks = models.CharField("If you found work, could you start within the next two weeks?", max_length=3, choices=YES_NO, blank=True)
    commute_frequency = models.CharField("How often do you travel from home to work / school / university?", max_length=20, choices=COMMUTE, blank=True)
    transport = models.CharField("Transport you use most often", max_length=20, choices=TRANSPORT, blank=True)
    work_place = models.CharField("Where do you work or study?", max_length=20, choices=WORK_PLACES, blank=True)
    work_municipality = models.CharField("Municipality", max_length=50, choices=MUNICIPALITY_CHOICES, blank=True)
    work_settlement = models.CharField("Settlement", max_length=100, blank=True)
    work_country = CountryField("Country", blank=True)

    # R3 40-42: veshtiresite dhe burimet e jeteses
    difficulty_seeing = models.CharField("Seeing, even with glasses", max_length=10, choices=DIFFICULTY, default="none")
    difficulty_hearing = models.CharField("Hearing, even with a hearing aid", max_length=10, choices=DIFFICULTY, default="none")
    difficulty_walking = models.CharField("Walking or climbing steps", max_length=10, choices=DIFFICULTY, default="none")
    difficulty_remembering = models.CharField("Learning, concentrating or remembering", max_length=10, choices=DIFFICULTY, default="none")
    difficulty_self_care = models.CharField("Daily self-care (dressing, washing, eating)", max_length=10, choices=DIFFICULTY, default="none")
    difficulty_communicating = models.CharField("Communicating (understanding others or being understood)", max_length=10, choices=DIFFICULTY, default="none")
    difficulty_onset = models.CharField("When did these difficulties appear?", max_length=20, choices=ONSET, blank=True)
    income_main = models.CharField("Main source of living in the last 12 months", max_length=20, choices=INCOME, blank=True)
    income_second = models.CharField("Second main source", max_length=20, choices=INCOME, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Details of {self.member}"



class WarDamage(models.Model):
    # R4: demet nga lufta 28.02.1998 - 11.06.1999
    DAMAGE_AMOUNTS = [
        ("up_to_10k", "Up to €10,000"),
        ("10k_20k", "€10,000 to €20,000"),
        ("20k_40k", "€20,000 to €40,000"),
        ("over_40k", "Over €40,000"),
    ]

    household = models.OneToOneField(Household, on_delete=models.CASCADE, related_name="war_damage")

    # R4 1-2: demet ekonomike
    economic_damage = models.CharField("Did your household have economic damage as a result of the war?", max_length=3, choices=YES_NO, blank=True)
    damage_municipality = models.CharField("Municipality", max_length=50, choices=MUNICIPALITY_CHOICES, blank=True)
    damage_settlement = models.CharField("Settlement", max_length=100, blank=True)
    damage_amount = models.CharField("Destroyed property (approximate amount)", max_length=20, choices=DAMAGE_AMOUNTS, blank=True)

    # R4 3-4: humbjet njerezore
    human_losses = models.CharField("Did your household have human losses as a result of the war?", max_length=3, choices=YES_NO, blank=True)
    killed = models.PositiveSmallIntegerField("Killed", null=True, blank=True)
    missing = models.PositiveSmallIntegerField("Missing", null=True, blank=True)
    wounded = models.PositiveSmallIntegerField("Wounded", null=True, blank=True)
    imprisoned = models.PositiveSmallIntegerField("Imprisoned", null=True, blank=True)

    # R4 5: pasoja tjera
    other_consequences = models.CharField("Other consequences (torture, violence, psychological effects…)?", max_length=3, choices=YES_NO, blank=True)

    contact_phone = models.CharField("Contact phone number", max_length=16, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"War damage of {self.household}"


class WarVictim(models.Model):
    # personat e vrare, te zhdukur, te plagosur ose te burgosur
    STATUSES = [
        ("killed", "Killed"),
        ("missing", "Missing"),
        ("wounded", "Wounded"),
        ("imprisoned", "Imprisoned"),
    ]

    war_damage = models.ForeignKey(WarDamage, on_delete=models.CASCADE, related_name="victims")
    full_name = models.CharField("First and last name", max_length=200)
    sex = models.CharField("Sex", max_length=10, choices=SEXES)
    status = models.CharField("What happened", max_length=20, choices=STATUSES)
    date_of_birth = models.DateField("Date of birth", null=True, blank=True)
    date_of_event = models.DateField("Date of death / disappearance", null=True, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.full_name



class MemberAbroad(models.Model):
    # S1: anetaret e ekonomise familjare qe jetojne jashte Kosoves
    EMIGRATION_REASONS = [
        ("employment", "Employment"),
        ("social_welfare", "Social welfare"),
        ("education", "Education / training"),
        ("family", "Family reunification"),
        ("war", "War '98–'99"),
        ("health", "Health"),
        ("other", "Other"),
    ]
    VISITS = [
        ("yearly", "Once a year"),
        ("twice_yearly", "Two or more times a year"),
        ("2_5_years", "Once every 2–5 years"),
        ("6_9_years", "Once every 6–9 years"),
        ("10_years", "Every 10 years or more"),
    ]
    EMPLOYMENT = [
        ("unemployed", "Unemployed"),
        ("employed", "Employed"),
        ("self_employed", "Self-employed"),
        ("retired", "Retired"),
    ]
    EDUCATION = [
        ("low", "Low (primary)"),
        ("medium", "Medium (secondary)"),
        ("high", "High (university)"),
        ("none", "No education"),
    ]
    MARITAL = [
        ("not_married", "Not married"),
        ("married", "Married"),
        ("cohabiting", "Cohabiting"),
    ]
    PROPERTY = [
        ("yes", "Yes"),
        ("no", "No"),
        ("shared", "Yes, shared with family in Kosovo"),
    ]

    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name="members_abroad")
    full_name = models.CharField("First and last name", max_length=200)
    sex = models.CharField("Sex", max_length=10, choices=SEXES)
    family_status = models.CharField("Family status", max_length=2, choices=Member.FAMILY_STATUSES)
    year_of_birth = models.PositiveSmallIntegerField("Year of birth", validators=[MinValueValidator(1900)])
    country_of_birth = CountryField("Country of birth")
    citizenship = CountryField("Citizenship")
    citizenship_2 = CountryField("Second citizenship", blank=True)
    year_left = models.PositiveSmallIntegerField("Year they left Kosovo", validators=[MinValueValidator(1900)])
    country_now = CountryField("Country where they live now")
    reason = models.CharField("Reason for emigrating", max_length=20, choices=EMIGRATION_REASONS)
    visits = models.CharField("How often they visit Kosovo", max_length=20, choices=VISITS)
    employment = models.CharField("Employment status", max_length=20, choices=EMPLOYMENT)
    education = models.CharField("Education completed", max_length=20, choices=EDUCATION)
    marital_status = models.CharField("Marital status", max_length=20, choices=MARITAL)
    property_in_kosovo = models.CharField("Property in Kosovo?", max_length=10, choices=PROPERTY)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.full_name


# ---------------------------------------------------------------
# Dokumentet e prones: pronesia dhe vendbanimi (i kontrollon admini)

def property_upload_path(instance, filename):
    # emer i rastesishem, qe mos me u ditur emri origjinal
    extension = os.path.splitext(filename)[1].lower()
    return f"property/{instance.building_id}/{uuid.uuid4().hex}{extension}"


class PropertyDocument(models.Model):
    CERTIFICATE = "certificate"
    OTHER_OWNERSHIP = "other_ownership"
    ELECTRICITY_BILL = "electricity_bill"
    WATER_BILL = "water_bill"
    OTHER_ADDRESS = "other_address"
    KINDS = [
        (CERTIFICATE, "Property certificate"),
        (OTHER_OWNERSHIP, "Other official document (ownership)"),
        (ELECTRICITY_BILL, "Electricity bill"),
        (WATER_BILL, "Water bill"),
        (OTHER_ADDRESS, "Other document with the address"),
    ]

    # dy grupet qe i kontrollon admini
    OWNERSHIP = "ownership"
    RESIDENCE = "residence"
    OWNERSHIP_KINDS = [CERTIFICATE, OTHER_OWNERSHIP]
    RESIDENCE_KINDS = [ELECTRICITY_BILL, WATER_BILL, OTHER_ADDRESS]

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(max_length=20, choices=KINDS)
    file = models.FileField(upload_to=property_upload_path, storage=private_storage)
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    @property
    def category(self):
        return self.OWNERSHIP if self.kind in self.OWNERSHIP_KINDS else self.RESIDENCE

    def __str__(self):
        return f"{self.get_kind_display()} ({self.building.reference_number})"