# ktu i importojm modelet qe Django me i gjet
from pages.login.models import User, IdentityDocument
from pages.db.administrimi.models import BlockedEmail, CensusPeriod, ChangeLog, Flag, HelpRequest
from pages.db.regjistrimi.models import (
    Building, Dwelling, Household, Member, TemporaryResident, Agriculture, PersonDetails,
    WarDamage, WarVictim, MemberAbroad, PropertyDocument
)