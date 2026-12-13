from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from pages.login.roles import ADMIN, SUPERVISOR, has_role, is_main_supervisor, role_required
from pages.logic.administrimi.census import (
    PERIOD_SHOW,
    PERIOD_SORTS,
    change_dates,
    countdown,
    create_period,
    current_period,
    day_label,
    end_now,
    list_periods,
    period_progress,
    period_years,
    start_now,
)
from pages.logic.administrimi.dashboard import map_data

from pages.logic.administrimi.citizens import (
    ROLE_CHOICES,
    SORTS,
    STATUS_CHOICES,
    TYPE_CHOICES,
    citizen_stats,
    count_citizens,
    get_user,
    search_users,
)
from pages.logic.administrimi.help import (
    MAX_PER_HOUR,
    STATE_CHOICES,
    TOPIC_CHOICES,
    WHO_CHOICES,
    admins_with_load,
    assign,
    close,
    count_open_help,
    create_help_request,
    get_help,
    give_back,
    list_help_requests,
    mark_answered,
    mark_spam,
    reopen,
    send_to_supervisor,
    take,
    take_back,
    too_many_requests,
    unassign,
    waiting_list,
)

from .forms import HelpRequestForm


# krejt ekipi hyn ketu
@role_required(ADMIN, SUPERVISOR)
def home(request):
    # filtri i pinave dhe a shihen panelet, krejt prej URL-se
    status = request.GET.get("status", "")
    period = current_period()
    return render(request, "administrimi/home.html", {
        "accounts": count_citizens(),
        "period": period,
        "left": countdown(period) if period else None,
        "data": map_data(status),
        "status": status,
        "panels_on": request.GET.get("panels") != "off",
        "maps_key": settings.GOOGLE_MAPS_API_KEY,
    })

    

@role_required(ADMIN, SUPERVISOR)
def citizens(request):
    # krejt filtrat vijn prej URL-se (?q=...&sort=...)
    query = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    citizen_type = request.GET.get("type", "")
    status = request.GET.get("status", "")
    date_from = request.GET.get("from", "")
    date_to = request.GET.get("to", "")
    sort = request.GET.get("sort", "newest")

    # i pranojm veq vlerat qe i njohim
    if role not in dict(ROLE_CHOICES):
        role = ""
    if citizen_type not in dict(TYPE_CHOICES):
        citizen_type = ""
    if status not in dict(STATUS_CHOICES):
        status = ""
    if sort not in dict(SORTS):
        sort = "newest"

    users = search_users(query, role, citizen_type, status, date_from, date_to, sort)

    # 25 per faqe
    paginator = Paginator(users, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    # teksti perfuni search: qka osht filtru
    filters_on = []
    if role:
        filters_on.append(dict(ROLE_CHOICES)[role])
    if citizen_type:
        filters_on.append(dict(TYPE_CHOICES)[citizen_type])
    if status:
        filters_on.append(dict(STATUS_CHOICES)[status])
    if date_from or date_to:
        filters_on.append("Joined " + (date_from or "…") + " to " + (date_to or "…"))

    # butoni i sortimit kalon te tjetri ne rradhe
    keys = [s[0] for s in SORTS]
    next_sort = keys[(keys.index(sort) + 1) % len(keys)]

    # supervizori e hap nje rresht poshte (?open=5&tab=history)
    is_supervisor = has_role(request.user, SUPERVISOR)
    open_person = None
    opened = request.GET.get("open", "")
    if is_supervisor and opened.isdigit():
        open_person = get_user(opened)
    tab = request.GET.get("tab", "account")
    if tab not in ["account", "household", "history"]:
        tab = "account"

    return render(request, "administrimi/citizens.html", {
        "page_obj": page_obj,
        "stats": citizen_stats(),
        "query": query,
        "role": role,
        "citizen_type": citizen_type,
        "status": status,
        "date_from": date_from,
        "date_to": date_to,
        "sort": sort,
        "sort_label": dict(SORTS)[sort],
        "next_sort": next_sort,
        "role_choices": ROLE_CHOICES,
        "type_choices": TYPE_CHOICES,
        "status_choices": STATUS_CHOICES,
        "filters_on": filters_on,
        "open_person": open_person,
        "tab": tab,
    })


# te dhenat e plota veq supervizori
@role_required(SUPERVISOR)
def citizen_detail(request, user_id):
    # "person" e jo "user", se "user" osht admini qe osht i loguar
    return render(request, "administrimi/citizen_detail.html", {
        "person": get_user(user_id),
        "open_help": count_open_help(),
    })


# kjo faqe osht publike, nuk ka nevoj me u logu
def help_page(request):
    if request.method == "POST":
        form = HelpRequestForm(request.POST)
        if form.is_valid():
            # max 3 mesazhe ne ore per 1 email
            if too_many_requests(form.cleaned_data["email"]):
                form.add_error(None, f"You've already sent {MAX_PER_HOUR} messages in the last hour. "
                                     "Please wait a bit, we'll answer the ones you sent.")
            else:
                create_help_request(form, request.user)
                # redirect qe mos me u qu prap kur bon refresh
                return redirect(reverse("help") + "?sent=1")
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {"name": request.user.get_full_name(), "email": request.user.email}
        form = HelpRequestForm(initial=initial)

    return render(request, "administrimi/help.html", {
        "form": form,
        "sent": request.GET.get("sent") == "1",
    })


@role_required(ADMIN, SUPERVISOR)
def help_requests(request):
    # filtrat vijn prej URL-se, i pranojm veq vlerat qe i njohim
    who = request.GET.get("who", "")
    state = request.GET.get("status", "")
    topic = request.GET.get("topic", "")
    query = request.GET.get("q", "").strip()
    if who not in dict(WHO_CHOICES):
        who = ""
    if state not in dict(STATE_CHOICES):
        state = ""
    if topic not in dict(TOPIC_CHOICES):
        topic = ""

    help_list = list_help_requests(request.user, who, state, topic, query)
    paginator = Paginator(help_list, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    # kerkesa e hapur djathtas: ajo e klikume, ose e para ne liste
    selected = None
    sel = request.GET.get("sel", "")
    if sel.isdigit():
        selected = get_help(sel)
    if selected is None and page_obj.object_list:
        selected = page_obj.object_list[0]

    # teksti perfuni search: qka osht filtru
    filters_on = []
    if who:
        filters_on.append(dict(WHO_CHOICES)[who])
    if state:
        filters_on.append(dict(STATE_CHOICES)[state])
    if topic:
        filters_on.append(dict(TOPIC_CHOICES)[topic])

    # mbas veprimit kthehemi ne te njejten pamje
    back = request.GET.copy()
    if selected:
        back["sel"] = selected.id

    is_supervisor = has_role(request.user, SUPERVISOR)
    waiting = waiting_list()

    return render(request, "administrimi/help_requests.html", {
        "page_obj": page_obj,
        "selected": selected,
        "is_mine": selected is not None and selected.assigned_to_id == request.user.id,
        "who": who,
        "state": state,
        "topic": topic,
        "query": query,
        "who_choices": WHO_CHOICES,
        "state_choices": STATE_CHOICES,
        "topic_choices": TOPIC_CHOICES,
        "filters_on": filters_on,
        "back": back.urlencode(),
        # keto veq supervizorit i duhen
        "admins": admins_with_load() if is_supervisor else [],
        "waiting_count": waiting.count(),
        "oldest": waiting.first(),
    })


@role_required(ADMIN, SUPERVISOR)
@require_POST
def help_request_status(request, help_id):
    me = request.user
    action = request.POST.get("action", "")
    is_supervisor = has_role(me, SUPERVISOR)
    ok = False

    # butonat e listes "Assign to" qojn "staff" = id e personit
    if request.POST.get("staff") and is_supervisor:
        ok = assign(help_id, request.POST.get("staff"))
    elif action == "take":
        ok = take(help_id, me)
    elif action == "take_over" and is_supervisor:
        ok = assign(help_id, me.id)
    elif action == "give_back":
        ok = give_back(help_id, me)
    elif action == "answered":
        ok = mark_answered(help_id, me)
    elif action == "to_supervisor":
        ok = send_to_supervisor(help_id, me)
    elif action == "take_back":
        ok = take_back(help_id, me)
    elif action == "spam":
        ok = mark_spam(help_id, me)
    elif action == "unassign" and is_supervisor:
        ok = unassign(help_id)
    elif action == "close":
        ok = close(help_id)
    elif action == "reopen":
        ok = reopen(help_id)

    if not ok:
        messages.error(request, "That didn't work. Someone may have changed this request first.")

    # kthehu te i njejti filter + e njejta kerkes
    url = reverse("administrimi_help")
    back = request.POST.get("back", "")
    if back:
        url = url + "?" + back
    return redirect(url)


def read_date(text):
    # data prej formes, None nese mungon ose osht gabim
    try:
        return parse_date(text or "")
    except ValueError:
        return None


# supervizoret e shohin, veq supervizori kryesor ndryshon
# supervizoret e shohin, veq supervizori kryesor ndryshon
@role_required(SUPERVISOR)
def census_periods(request):
    # filtrat vijn prej URL-se, i pranojm veq vlerat qe i njohim
    sort = request.GET.get("sort", "newest")
    show = request.GET.get("show", "all")
    if sort not in dict(PERIOD_SORTS):
        sort = "newest"
    if show not in dict(PERIOD_SHOW):
        show = "all"
    year_from = request.GET.get("from", "")
    year_to = request.GET.get("to", "")
    year_from = int(year_from) if year_from.isdigit() else None
    year_to = int(year_to) if year_to.isdigit() else None

    current = current_period()
    return render(request, "administrimi/census_periods.html", {
        "current": current,
        "left": countdown(current) if current else None,
        "day_label": day_label(current) if current else "",
        "progress": period_progress(current) if current else 0,
        "periods": list_periods(sort, show, year_from, year_to),
        "sort": sort,
        "show": show,
        "sort_choices": PERIOD_SORTS,
        "show_choices": PERIOD_SHOW,
        "sort_label": dict(PERIOD_SORTS)[sort],
        "show_label": dict(PERIOD_SHOW)[show],
        "years": period_years(),
        "year_from": year_from,
        "year_to": year_to,
        "filtered": sort != "newest" or show != "all" or year_from or year_to,
        "can_change": is_main_supervisor(request.user),
    })


@role_required(SUPERVISOR)
@require_POST
def census_period_action(request):
    # kontrolli edhe ketu, jo veq te butoni, se forma munet me u qu edhe pa faqe
    if not is_main_supervisor(request.user):
        messages.error(request, "Only the main supervisor can change census periods.")
        return redirect("administrimi_census")

    action = request.POST.get("action", "")
    period_id = request.POST.get("period", "")
    if not period_id.isdigit():
        period_id = 0
    start = read_date(request.POST.get("start"))
    end = read_date(request.POST.get("end"))

    error = ""
    if action == "create":
        error = create_period(start, end)
    elif action == "dates":
        error = change_dates(period_id, start, end)
    elif action == "start_now":
        if not start_now(period_id):
            error = "This census period has already started."
    elif action == "end_now":
        if not end_now(period_id):
            error = "This census period has already ended."

    if error:
        messages.error(request, error)
    return redirect("administrimi_census")