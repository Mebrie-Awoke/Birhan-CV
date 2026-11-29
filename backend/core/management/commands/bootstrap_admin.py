import os

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.mongo import collections, ensure_indexes


class Command(BaseCommand):
    help = "Create the initial administrator from temporary Render environment variables."

    def handle(self, *args, **options):
        username = os.environ.get("PROSPIRA_BOOTSTRAP_ADMIN_USERNAME", "").strip()
        email = os.environ.get("PROSPIRA_BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("PROSPIRA_BOOTSTRAP_ADMIN_PASSWORD", "")

        if not all((username, email, password)):
            raise CommandError("All required bootstrap administrator environment variables must be set.")
        if len(username) < 3 or "@" not in email:
            raise CommandError("A valid username and email are required.")
        if len(password) < 8:
            raise CommandError("Temporary administrator password must be at least 8 characters.")

        ensure_indexes()
        users = collections()["users"]
        username_normalized = username.casefold()
        existing = users.find_one({
            "$or": [
                {"username_normalized": username_normalized},
                {"email_normalized": email},
            ]
        })

        if existing:
            if (
                existing.get("username_normalized") != username_normalized
                or existing.get("email_normalized") != email
            ):
                raise CommandError("Username or email is already assigned to another account.")
            users.update_one(
                {"_id": existing["_id"]},
                {"$set": {
                    "is_active": True,
                    "is_banned": False,
                    "is_staff": True,
                    "is_superuser": True,
                    "first_name": "Mebrie",
                    "last_name": "Awoke",
                    "updated_at": timezone.now(),
                }},
            )
            self.stdout.write(self.style.SUCCESS(
                "Existing matching account promoted to administrator; password unchanged."
            ))
            return

        users.insert_one({
            "username": username,
            "username_normalized": username_normalized,
            "email": email,
            "email_normalized": email,
            "password": make_password(password),
            "first_name": "Mebrie",
            "last_name": "Awoke",
            "is_active": True,
            "is_banned": False,
            "is_staff": True,
            "is_superuser": True,
            "token_version": 0,
            "created_at": timezone.now(),
            "updated_at": timezone.now(),
        })
        self.stdout.write(self.style.SUCCESS("Initial administrator account created successfully."))
