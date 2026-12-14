from django.db import transaction
from django.utils import timezone

from pages.db.regjistrimi.models import PropertyDocument
from pages.login.models import PENDING


def documents_by_kind(building):
    # dokumentet e ngarkuara, sipas llojit: {"certificate": doc, ...}
    return {doc.kind: doc for doc in building.documents.all()}


def documents_complete(building):
    # hapi Documents osht kry: te dhenat jane konfirmu, ka te pakten
    # nje dokument per pronesine edhe nje per vendbanimin
    kinds = set(building.documents.values_list("kind", flat=True))
    return (
        building.details_confirmed_at is not None
        and bool(kinds & set(PropertyDocument.OWNERSHIP_KINDS))
        and bool(kinds & set(PropertyDocument.RESIDENCE_KINDS))
    )


@transaction.atomic
def save_property_documents(building, files):
    # files: {"certificate": file, "water_bill": file, ...}, veq ato qe u zgjodhen tani
    changed = set()
    for kind, file in files.items():
        if not file:
            continue
        # i njejti lloj zevendesohet: fshihet fajlli i vjeter
        for old in PropertyDocument.objects.filter(building=building, kind=kind):
            old.file.delete(save=False)
            old.delete()
        doc = PropertyDocument.objects.create(
            building=building, kind=kind, file=file, original_name=file.name[:255],
        )
        changed.add(doc.category)

    # dokument i ri = kontrollohet prape nga admini
    for category in changed:
        setattr(building, f"{category}_status", PENDING)
        setattr(building, f"{category}_reason", "")
        setattr(building, f"{category}_checked_at", None)
        setattr(building, f"{category}_checked_by", None)

    building.details_confirmed_at = timezone.now()
    building.save()