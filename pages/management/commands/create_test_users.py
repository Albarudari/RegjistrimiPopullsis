from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone

from pages.login.roles import ADMIN, CITIZEN

User = get_user_model()


class Command(BaseCommand):
    help = "I krijon rolet ADMIN edhe CITIZEN, plus nga nje user per test."

    def handle(self, *args, **options):
        admin_group, _ = Group.objects.get_or_create(name=ADMIN)
        citizen_group, _ = Group.objects.get_or_create(name=CITIZEN)

        # te dhena te shpikura, jo njerez te vertete
        self.make_user("admin@example.com", "1000000001", "+38344000001", "Admin@2026",
                       "Test", "Admin", admin_group)
        self.make_user("citizen@example.com", "1000000002", "+38344000002", "Citizen@2026",
                       "Test", "Citizen", citizen_group)

    def make_user(self, email, personal_id, phone_number, password, first_name, last_name, group):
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
        user.groups.add(group)
        self.stdout.write(f"{email} gati (roli {group.name})")