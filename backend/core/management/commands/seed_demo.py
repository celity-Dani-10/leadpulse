from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Lead, ActivityLog

User = get_user_model()


class Command(BaseCommand):
    help = "Creates a demo admin and member user, plus a couple of sample leads."

    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(
            email="admin@demo.com",
            defaults={"full_name": "Demo Admin", "role": User.ROLE_ADMIN, "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password("DemoAdmin123!")
            admin.save()
            self.stdout.write(self.style.SUCCESS("Created admin@demo.com / DemoAdmin123!"))

        member, created = User.objects.get_or_create(
            email="member@demo.com",
            defaults={"full_name": "Demo Member", "role": User.ROLE_MEMBER},
        )
        if created:
            member.set_password("DemoMember123!")
            member.save()
            self.stdout.write(self.style.SUCCESS("Created member@demo.com / DemoMember123!"))

        if not Lead.objects.exists():
            lead = Lead.objects.create(
                full_name="Jordan Blake", email="jordan@example.com",
                company="Acme Retail", status=Lead.STATUS_NEW, assigned_to=member,
            )
            ActivityLog.objects.create(lead=lead, actor=admin, action=ActivityLog.ACTION_CREATED, detail="Seeded demo lead")
            self.stdout.write(self.style.SUCCESS("Seeded a demo lead"))

        self.stdout.write(self.style.SUCCESS("Done."))
