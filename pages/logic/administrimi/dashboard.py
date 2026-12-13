from pages.shared.contracts import regjistrimi_service


def map_data(status=""):
    # te dhenat e regjistrimit per harten, permes sherbimit te regjistrimit
    try:
        service = regjistrimi_service()
    except ImportError:
        # sherbimi i regjistrimit ende nuk osht ne kete branch, panelet dalin me "—"
        return None

    totals = service.totals()

    # 8 komunat ma te medha, gjatesia e vijes sipas te parit
    cities = service.people_by_city()[:8]
    top = cities[0]["people"] if cities else 0
    for city in cities:
        city["width"] = round(city["people"] * 100 / top) if top else 0

    # lartesia e shtyllave sipas grupit ma te madh
    ages = service.age_groups()
    most = max([a["people"] for a in ages] + [1])
    for age in ages:
        age["height"] = round(age["people"] * 100 / most)

    # perqindjet per rrethin e statusit
    counts = service.status_counts()
    total = counts["total"] or 1
    submitted = round(counts["submitted"] * 100 / total)
    in_progress = round(counts["in_progress"] * 100 / total)

    # pinat: derguar, ne proces (ka anetare), ose pa fillu
    pins = service.find_area()
    for pin in pins:
        if pin["status"] == "submitted":
            pin["kind"] = "submitted"
        elif pin["members"]:
            pin["kind"] = "progress"
        else:
            pin["kind"] = "empty"
    if status in ["submitted", "progress", "empty"]:
        pins = [p for p in pins if p["kind"] == status]

    return {
        "totals": totals,
        "cities": cities,
        "ages": ages,
        "submitted": submitted,
        "in_progress": in_progress,
        "empty": 100 - submitted - in_progress,
        "progress_end": submitted + in_progress,
        "status_total": counts["total"],
        "pins": pins,
    }