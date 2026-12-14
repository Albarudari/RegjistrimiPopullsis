# RegjistrimiPopullsis

Population registration web app for Kosovo, built for Dizajni i Sistemit te Softuerit-UBT.

## Responsibilities

| Member | Module | Packages and classes |
|---|---|---|
| Gerte Borovci | Regjistrimi | pages/ui/regjistrimi/, pages/logic/regjistrimi/, pages/db/regjistrimi/, templates/regjistrimi/, static/js/regjistrimi_map.js, Building, Dwelling, Household, Member, TemporaryResident, MemberAbroad, Agriculture, PersonDetails, WarDamage, WarVictim, ReferenceNumberFactory, RegjistrimiReader |
| Alba Rudari | Administrimi | pages/ui/administrimi/, pages/logic/administrimi/, pages/db/administrimi/, templates/administrimi/, static/css/administrimi.css, HelpRequest, HelpRequestForm, CensusPeriod, CensusPeriodService, Flag, ChangeLog, BlockedEmail |
| Both | Shared and login | pages/login/, pages/shared/, config/, templates/base.html, templates/navbar.html, templates/home.html, static/css/style.css, User, UserManager, PersonalNumberBackend, SignUpForm, LoginForm, LetterNumberSymbolValidator, RegjistrimiService, AdministrimiService |

Login and auth are shared/ not a separate module, We use layered architecture and work on separate branches before merging to main