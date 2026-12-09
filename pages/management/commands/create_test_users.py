from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone

from pages.login.roles import ADMIN, CITIZEN, SUPERVISOR

User = get_user_model()


class Command(BaseCommand):
    help = "I krijon rolet edhe nga nje user per test per qdo rol."

    def handle(self, *args, **options):
        admin_group, _ = Group.objects.get_or_create(name=ADMIN)
        citizen_group, _ = Group.objects.get_or_create(name=CITIZEN)
        supervisor_group, _ = Group.objects.get_or_create(name=SUPERVISOR)

        # te dhena te shpikura, jo njerez te vertete
        # krejt e kan edhe CITIZEN qe me mujt me u regjistru vet
        self.make_user("admin@example.com", "1000000001", "+38344000001", "Admin@2026",
                       "Test", "Admin", [admin_group, citizen_group])
        self.make_user("citizen@example.com", "1000000002", "+38344000002", "Citizen@2026",
                       "Test", "Citizen", [citizen_group])
        # supervizori kryesor, veq ky munet me shtu supervizor tjere
        self.make_user("supervisor@example.com", "1000000003", "+38344000003", "Supervisor@2026",
                       "Test", "Supervisor", [supervisor_group, citizen_group], main_supervisor=True)

    def make_user(self, email, personal_id, phone_number, password, first_name, last_name, groups,
                  main_supervisor=False):
        user = User.objects.filter(email=email).first()
        # e krijojm veq nese s'ekziston
        if not user:
            user = User.objects.create_user(
                email=email,
                personal_id=personal_id,
                phone_number=phone_number,
                password=password,
                first_name=first_name,
                last_name=last_name,
                declaration_accepted_at=timezone.now(),
            )
        for group in groups:
            user.groups.add(group)

        if main_supervisor:
            user.is_superuser = True
            user.save()

        names = ", ".join(group.name for group in groups)
        self.stdout.write(f"{email} gati (rolet: {names})")