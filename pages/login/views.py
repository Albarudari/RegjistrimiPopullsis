from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


from .roles import ADMIN, ENUMERATOR, has_role


class LoginPage(auth_views.LoginView):


    # Our login page
    template_name = "login/login.html"




@login_required
def after_login(request):
    # Send user to the right page based on their role



    if has_role(request.user, ADMIN):
        return redirect("administrimi_home")
    if has_role(request.user, ENUMERATOR):
        return redirect("regjistrimi_home")




    # If user has no role, go back to login
    return redirect("login")