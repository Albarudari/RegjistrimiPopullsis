# RegjistrimiPopullsis

Population registration web app for Kosovo, built for Dizajni i Sistemit te Softuerit - UBT.

## Responsibilities

| Member | Module | Packages and classes |
|---|---|---|
| Gerte Borovci | Regjistrimi | `pages/ui/regjistrimi/`, `pages/logic/regjistrimi/`, `pages/db/regjistrimi/`, `templates/regjistrimi/`, `static/js/regjistrimi_map.js`, `building_service.py`, `step_service.py`, `document_service.py`, `regjistrimi_service.py`, Building, Dwelling, Household, Member, TemporaryResident, MemberAbroad, Agriculture, PersonDetails, PropertyDocument, WarDamage, WarVictim, ReferenceNumberFactory, RegjistrimiReader |
| Alba Rudari | Administrimi | `pages/ui/administrimi/`, `pages/logic/administrimi/`, `pages/db/administrimi/`, `templates/administrimi/`, `static/css/administrimi.css`, `census.py`, `dashboard.py`, `citizens.py`, `help.py`, `flags.py`, `accounts.py`, `staff.py`, HelpRequest, HelpRequestForm, CensusPeriod, CensusPeriodService, Flag, ChangeLog, BlockedEmail |
| Both | Shared and login | `pages/login/`, `pages/shared/`, `config/`, `templates/base.html`, `templates/navbar.html`, `templates/home.html`, `static/css/style.css`, User, UserManager, IdentityDocument, PersonalNumberBackend, SignUpForm, LoginForm, LetterNumberSymbolValidator, role_required, RegjistrimiService, AdministrimiService |

Login and authentication are shared and do not count as a separate module.

## Architecture

The project uses layered architecture with three layers: `ui`, `logic` and `db`. Each layer only calls the layer directly below it. The two modules do not import each other's implementation directly and communicate through the contracts in `pages/shared/contracts.py`. Login and configuration are shared. We work on separate branches and merge our changes to `main`.

## Design patterns

- Facade: `RegjistrimiReader`, `CensusPeriodService`
- Factory: `ReferenceNumberFactory`, `regjistrimi_service()`, `administrimi_service()`
- Decorator: `role_required`