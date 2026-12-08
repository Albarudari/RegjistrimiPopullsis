# RegjistrimiPopullsis

This is a project for the course Dizajni i Sistemit të Softuerit at UBT

The project is a web application for registering the population in Kosovo. Citizens living in Kosovo or abroad and foreigners with a residence permit can create an account and register their household using the map.

Admins can manage registrations, citizens and help requests, and view population statistics.




## Team members and responsibilities

The project is developed by 2 students. Each member is responsible for one module.

| Member | Module | Packages / classes |
|---|---|---|
| Gerte Borivci | Regjistrimi | `pages/ui/regjistrimi/`, `pages/logic/regjistrimi/`, `pages/db/regjistrimi/`, `templates/regjistrimi/`, `static/js/regjistrimi_map.js` |
| Alba Rudari | Administrimi | `pages/ui/administrimi/`, `pages/logic/administrimi/`, `pages/db/administrimi/`, `templates/administrimi/`, `static/css/administrimi.css`, `HelpRequest`, `HelpRequestForm` |
| Both | Login and shared parts | `pages/login/`, `pages/shared/`, `config/`, `templates/base.html`, `templates/navbar.html`, `templates/home.html`, `static/css/style.css` |

Some classes are shared between both members: `User`, `UserManager`, `PersonalNumberBackend`, `SignUpForm`, `LoginForm` and `LetterNumberSymbolValidator`.

Login and authentication are shared work and are not counted as separate modules.





## Architecture

We use **Layered Architecture**. The system has three layers:

1. Presentation - pages and forms
2. Business Logic - system functions and rules
3. Data - database and stored information

Each module has its own folders in all three layers.

```text
pages/
  ui/
    regjistrimi/
    administrimi/
  logic/
    regjistrimi/
    administrimi/
  db/
    regjistrimi/
    administrimi/
  shared/
  login/
```



## Module communication

The two modules are panned exchange information using services and events.

| Module | Provides | Needs |
|---|---|---|
| Regjistrimi | Household information and submitted registrations | Active census period from Administrimi |
| Administrimi | Active census period and area information | Registration data from Regjistrimi |

The planned services and classes are `RegjistrimiService`, `AdministrimiService`, `SubmissionEvent` and `SubmissionListener`.




## Documentation

Project documents are saved in the `docs/` folder:

- Conceptual Model
- SAD (Software Architecture Document)
- DDD (Detailed Design Document)




## Git and branches

We use three branches:

- `main` - main project version
- `regjistrimi` - Gerte's branch
- `administrimi` - Alba's branch

Each member works on their own branch and commits continuously using their own GitHub account. Changes are merged into `main`.