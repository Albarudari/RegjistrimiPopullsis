from django.shortcuts import render
from pages.login.roles import ENUMERATOR, role_required


# Lejon qasjen vetem per ENUMERATOR
@role_required(ENUMERATOR)
def home(request):
    # Hap faqen kryesore te regjistrimit
    return render(request, "regjistrimi/home.html")