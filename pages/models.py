# ktu i importojm modelet qe Django me i gjet
from pages.login.models import User
from pages.db.administrimi.models import CensusPeriod, HelpRequest
from pages.db.regjistrimi.models import (
    Building, Dwelling, Household, Member, TemporaryResident, Agriculture, PersonDetails,
    WarDamage, WarVictim, MemberAbroad,
)