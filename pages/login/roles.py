from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect

# rolet qe i kemi, qdo user e ka nje grup me kete emer
ADMIN = "ADMIN"
CITIZEN = "CITIZEN"


def has_role(user, role):
    # a osht i loguar edhe a e ka rolin
    return user.is_authenticated and user.groups.filter(name=role).exists()


def role_required(role):
    # veq ky rol munet me hy
    def decorator(view):
        def wrapper(request, *args, **kwargs):
            # s'osht i loguar: qoje te login-i
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            # osht i loguar po s'e ka rolin: qoje te faqja e vet
            if not has_role(request.user, role):
                return redirect("after_login")
            return view(request, *args, **kwargs)
        return wrapper
    return decorator