from django.conf import settings
from django.shortcuts import render


# Faqja Registration - me harten Google
def home(request):
    return render(request, "regjistrimi/home.html", {
        "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
    })