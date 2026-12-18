from django.contrib.auth import login as auth_login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LoginForm, SignUpForm
from .models import IdentityDocument
from .roles import CITIZEN, TEAM_ROLES, has_any_role, has_role


class LoginPage(auth_views.LoginView):
    template_name = "login/login.html"
    authentication_form = LoginForm
    # mas login-it qoje te after_login
    next_page = "after_login"


def signup(request):
    if request.user.is_authenticated:
        return redirect("after_login")

    if request.method == "POST":
        # request.FILES: fotot e dokumenteve
        form = SignUpForm(request.POST, request.FILES)
        if form.is_valid():
            # useri edhe dokumentet ruhen bashke, ose asnjena
            with transaction.atomic():
                user = form.save()

                # krejt qe bojn sign up jon CITIZEN, adminat i bojm vet
                citizen_group, _ = Group.objects.get_or_create(name=CITIZEN)
                user.groups.add(citizen_group)

            auth_login(request, user)
            return redirect("after_login")
    else:
        form = SignUpForm()

    return render(request, "login/signup.html", {"form": form})


@login_required
def after_login(request):
    # e qon userin te faqja e vet, varet qfare roli e ka
    # ekipi (admin, supervizor) shkon te administrimi edhe pse e ka edhe CITIZEN
    if has_any_role(request.user, TEAM_ROLES):
        return redirect("administrimi_home")
    if has_role(request.user, CITIZEN):
        return redirect("regjistrimi_home")

    # nese s'ka rol, kthehet te login-i
    return redirect("login")


# hap nje foto te ID-se ose pasaportes: veq pronari ose stafi (admin, supervizor)
# te tjeret marrin 404, qe mos me ditur as qe ekziston
@login_required
def identity_file(request, document_id):
    document = get_object_or_404(IdentityDocument, id=document_id)
    is_owner = document.user_id == request.user.id
    if not is_owner and not has_any_role(request.user, TEAM_ROLES):
        raise Http404
    response = FileResponse(document.file.open("rb"))
    # browseri mos e ruj ne cache
    response["Cache-Control"] = "no-store"
    return response
