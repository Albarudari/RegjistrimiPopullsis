from .roles import ADMIN, CITIZEN, has_role


def roles(request):
    # qdo faqe e di a osht useri admin apo citizen
    return {
        "is_admin": has_role(request.user, ADMIN),
        "is_citizen": has_role(request.user, CITIZEN),
    }