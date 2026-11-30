from django.shortcuts import render
from pages.login.roles import ADMIN, role_required


# Lejon qasjen vetem per ADMIN
@role_required(ADMIN)
def home(request):
    # Hap faqen kryesore te administrimit
    return render(request, "administrimi/home.html")