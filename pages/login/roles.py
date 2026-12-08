from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect

# rolet qe i kemi, qdo user e ka nje grup me kete emer
ADMIN = "ADMIN"
CITIZEN = "CITIZEN"
SUPERVISOR = "SUPERVISOR"

# keta hyjn ne anen e administrimit
TEAM_ROLES = [ADMIN, SUPERVISOR]


def has_role(user, role):
    # a osht i loguar edhe a e ka rolin
    return user.is_authenticated and user.groups.filter(name=role).exists()


def has_any_role(user, roles):
    # mjafton me pas nje prej roleve
    return user.is_authenticated and user.groups.filter(name__in=roles).exists()


def is_main_supervisor(user):
    # supervizori kryesor = SUPERVISOR + is_superuser (e bon veq komanda)
    return has_role(user, SUPERVISOR) and user.is_superuser


def role_required(*roles):
    # veq keta role munen me hy, p.sh. role_required(ADMIN, SUPERVISOR)
    def decorator(view):
        def wrapper(request, *args, **kwargs):
            # s'osht i loguar: qoje te login-i
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            # osht i loguar po s'e ka rolin: qoje te faqja e vet
            if not has_any_role(request.user, roles):
                return redirect("after_login")
            return view(request, *args, **kwargs)
        return wrapper
    return decorator
