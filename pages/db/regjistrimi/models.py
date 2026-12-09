from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Building(models.Model):
    # R1 pyetja 3: lloji i ndertese
    HOUSE = "house"
    APARTMENT_BUILDING = "apartment_building"
    MIXED = "mixed"
    COLLECTIVE = "collective"
    OTHER = "other"
    BUILDING_TYPES = [
        (HOUSE, "Family house"),
        (APARTMENT_BUILDING, "Apartment building"),
        (MIXED, "Residential and business"),
        (COLLECTIVE, "Collective living quarters"),
        (OTHER, "Other"),
    ]

    # R1 pyetja 4: per qka perdoret
    BUILDING_USES = [
        ("living", "Living only"),
        ("living_business", "Living and business"),
        ("business", "Mainly business"),
        ("not_used", "Not in use"),
    ]

    # C1 pyetja 97: lloji i banimit kolektiv
    COLLECTIVE_TYPES = [
        ("dormitory", "Student dormitory"),
        ("elderly_home", "Care home for the elderly"),
        ("hospital", "Hospital"),
        ("prison", "Prison"),
        ("other", "Other"),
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

    # pyetja 1: adresa (vjen prej Google, useri munet me rregullu)
    address = models.CharField("Address from the map", max_length=255, blank=True)
    municipality = models.CharField("Municipality", max_length=100, blank=True)
    settlement = models.CharField("Settlement", max_length=100, blank=True)
    street = models.CharField("Street", max_length=150, blank=True)
    house_number = models.CharField("Number", max_length=10, blank=True)

    # pyetja 2: lokacioni prej pinit
    latitude = models.DecimalField(max_digits=9, decimal_places=6,
                                   validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6,
                                    validators=[MinValueValidator(-180), MaxValueValidator(180)])
    pin_moved = models.BooleanField("Pin moved manually", default=False)

    # pyetjet 3-5 (bosh deri sa useri e plotson hapin 1)
    building_type = models.CharField("Type of building", max_length=30, choices=BUILDING_TYPES, blank=True)
    building_use = models.CharField("Building use", max_length=30, choices=BUILDING_USES, blank=True)
    dwelling_units = models.PositiveSmallIntegerField("Dwelling units in the building", null=True, blank=True,
                                                      validators=[MinValueValidator(1), MaxValueValidator(1000)])

    # C1/C2, veq per banim kolektiv (pyetjet 95, 97, 98, 99)
    collective_name = models.CharField("Name of the institution", max_length=150, blank=True)
    collective_type = models.CharField("Type of collective quarters", max_length=30, choices=COLLECTIVE_TYPES, blank=True)
    collective_residents = models.PositiveIntegerField("People living there", null=True, blank=True)
    collective_households = models.PositiveSmallIntegerField("Collective households", null=True, blank=True)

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