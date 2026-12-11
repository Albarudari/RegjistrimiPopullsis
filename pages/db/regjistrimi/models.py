from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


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
    # R1 pyetja 6: lloji i njesise banesore
    DWELLING_TYPES = [
        ("conventional", "Conventional dwelling"),
        ("other", "Other housing unit (e.g. basement, container)"),
    ]
    # pyetja 7
    USUAL_RESIDENCE = [
        ("yes", "Yes"),
        ("no", "No, seasonal or secondary"),
    ]
    # pyetja 8
    OCCUPIED = "occupied"
    UNOCCUPIED = "unoccupied"
    OCCUPANCY = [
        (OCCUPIED, "Occupied"),
        (UNOCCUPIED, "Unoccupied"),
    ]
    # pyetja 12
    WATER_SUPPLY = [
        ("public", "Public water network"),
        ("well", "Own well"),
        ("village", "Village water system"),
        ("other", "Other"),
        ("none", "No water supply"),
    ]
    # pyetja 13
    YES_NO = [
        ("yes", "Yes"),
        ("no", "No"),
    ]
    # pyetja 14
    SEWAGE = [
        ("public", "Public sewer"),
        ("septic", "Septic tank"),
        ("none", "None"),
    ]
    # pyetja 15
    HEATING = [
        ("district", "Central (district) heating"),
        ("own_central", "Own central heating"),
        ("stove", "Wood or coal stove"),
        ("electric", "Electric heaters"),
        ("none", "No heating"),
    ]
    # pyetja 16
    OWNERSHIP = [
        ("owned", "Owned by a household member"),
        ("rented", "Rented"),
        ("free", "Used for free (family, friends)"),
        ("public", "Public or social housing"),
        ("other", "Other"),
    ]

    # nje banese per regjistrim (banesa e userit ne kete ndertese)
    building = models.OneToOneField(Building, on_delete=models.CASCADE, related_name="dwelling")

    # pyetjet 6-8 (gjithmone)
    dwelling_type = models.CharField("Type of dwelling unit", max_length=20, choices=DWELLING_TYPES)
    usual_residence = models.CharField("Used as a usual residence", max_length=5, choices=USUAL_RESIDENCE)
    occupancy = models.CharField("Occupied or unoccupied", max_length=20, choices=OCCUPANCY)

    # pyetjet 9-16 (veq nese banesa osht e banuar)
    households = models.PositiveSmallIntegerField("Households living in it", null=True, blank=True,
                                                  validators=[MinValueValidator(1), MaxValueValidator(20)])
    rooms = models.PositiveSmallIntegerField("Number of rooms", null=True, blank=True,
                                             validators=[MinValueValidator(1), MaxValueValidator(50)])
    floor_area = models.PositiveIntegerField("Floor area (m²)", null=True, blank=True,
                                             validators=[MinValueValidator(5), MaxValueValidator(2000)])
    water_supply = models.CharField("Water supply", max_length=20, choices=WATER_SUPPLY, blank=True)
    electricity = models.CharField("Electricity", max_length=5, choices=YES_NO, blank=True)
    sewage = models.CharField("Sewage", max_length=20, choices=SEWAGE, blank=True)
    heating = models.CharField("Heating", max_length=20, choices=HEATING, blank=True)
    ownership = models.CharField("Ownership status", max_length=20, choices=OWNERSHIP, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Dwelling of {self.building}"