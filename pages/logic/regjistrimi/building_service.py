from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from pages.db.regjistrimi.models import Building


class ReferenceNumberFactory:
    # Factory pattern: krejt numrat e references krijohen veq ketu
    # p.sh. RKS-2026-000001
    PREFIXES = {
        "building": "RKS",
    }

    @staticmethod
    def create(kind, number):
        prefix = ReferenceNumberFactory.PREFIXES[kind]
        year = timezone.now().year
        return f"{prefix}-{year}-{number:06d}"


# ~10 metra, sa me dite qe osht i njejti vend
NEARBY = Decimal("0.0001")


def find_existing(user, latitude, longitude):
    # a e ka fillu ky user tashma regjistrimin ne kete vend
    return Building.objects.filter(
        user=user,
        latitude__range=(latitude - NEARBY, latitude + NEARBY),
        longitude__range=(longitude - NEARBY, longitude + NEARBY),
    ).first()


@transaction.atomic
def start_building(user, data):
    # krijon regjistrimin e ri (draft) me te dhenat e pinit
    building = Building.objects.create(user=user, **data)

    # numri prej id-se, kshtu osht gjithmone unik
    building.reference_number = ReferenceNumberFactory.create("building", building.id)
    building.save(update_fields=["reference_number"])
    return building

@transaction.atomic
def find_or_start_building(user, data):
    # kontrolli edhe krijimi ne te njejtin transaksion:
    # dy klikime njekohesisht nuk krijojne dy regjistrime
    existing = find_existing(user, data["latitude"], data["longitude"])
    if existing:
        return existing, False
    return start_building(user, data), True