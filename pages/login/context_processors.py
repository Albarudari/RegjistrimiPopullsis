from pages.logic.administrimi.flags import count_waiting
from pages.logic.administrimi.help import count_open_help

from .roles import ADMIN, CITIZEN, SUPERVISOR, TEAM_ROLES, has_any_role, has_role, is_main_supervisor


def roles(request):
    # qdo faqe e di qfare roli e ka useri
    user = request.user
    is_team = has_any_role(user, TEAM_ROLES)
    is_supervisor = has_role(user, SUPERVISOR)
    return {
        "is_admin": has_role(user, ADMIN),
        "is_citizen": has_role(user, CITIZEN),
        "is_supervisor": is_supervisor,
        "is_main_supervisor": is_main_supervisor(user),
        # krejt ekipi: admin edhe supervizor
        "is_team": is_team,
        # numrat ne navbar, veq per ata qe i shohin qe mos me bo query per qdo vizitor
        "open_help": count_open_help() if is_team else 0,
        "waiting_flags": count_waiting() if is_supervisor else 0,
    }