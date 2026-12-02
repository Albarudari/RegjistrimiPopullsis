from django.contrib.auth import get_user_model
from django.shortcuts import render

from pages.login.roles import CITIZEN

User = get_user_model()


# faqja kryesore
def home(request):
    # sa qytetare kan llogari
    total = User.objects.filter(groups__name=CITIZEN).count()

    # TODO: kur Gerte e bon formularin, ketu numrojm sa e kan dorezu
    completed = 0
    in_progress = total - completed

    completed_percent = round(completed * 100 / total) if total else 0
    in_progress_percent = 100 - completed_percent if total else 0

    return render(request, "home.html", {
        "total": total,
        "completed_percent": completed_percent,
        "in_progress_percent": in_progress_percent,
    })