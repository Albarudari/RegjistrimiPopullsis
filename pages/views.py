from django.shortcuts import render


# Faqja kryesore (Home) - pa harte
def home(request):
    return render(request, "home.html")