from django.conf import settings
from django.shortcuts import render

from pages.login.roles import CITIZEN, role_required


# faqja me harte, veq per CITIZEN
@role_required(CITIZEN)
def home(request):
    return render(request, "regjistrimi/home.html", {
        "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
    })