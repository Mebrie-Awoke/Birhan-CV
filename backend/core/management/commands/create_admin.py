from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.hashers import make_password
from getpass import getpass

from core.mongo import collections, ensure_indexes


class Command(BaseCommand):
    help = "Create or promote a Prospira administrator in MongoDB."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)
        parser.add_argument("--first-name", default="")
        parser.add_argument("--last-name", default="")

    def handle(self, *args, **options):
        username = options["username"].strip()
        email = options["email"].strip().lower()
        first_name = options["first_name"].strip()[:150]
        last_name = options["last_name"].strip()[:150]
        password = getpass("Administrator password (minimum 14 characters): ")
        confirmation = getpass("Confirm administrator password: ")

        if len(username) < 3:
            raise CommandError("Username must be at least 3 characters.")
        if len(password) < 14:
            raise CommandError("Password must be at least 14 characters.")
        if password != confirmation:
            raise CommandError("Passwords do not match.")
        if not email or "@" not in email:
            raise CommandError("A valid email address is required.")

        ensure_indexes()
        users = collections()["users"]
        normalized_username = username.casefold()
        existing = users.find_one({
            "$or": [
                {"username_normalized": normalized_username},
                {"email_normalized": email},
            ]
        })
        if existing and (
            existing.get("username_normalized") != normalized_username
            or existing.get("email_normalized") != email
        ):
            raise CommandError(
                "Username or email is already assigned to a different account."
            )

        fields = {
            "username": username,
            "username_normalized": normalized_username,
            "email": email,
            "email_normalized": email,
            "password": make_password(password),
            "is_active": True,
            "is_banned": False,
            "is_staff": True,
            "is_superuser": True,
            "first_name": first_name or (existing.get("first_name", "") if existing else ""),
            "last_name": last_name or (existing.get("last_name", "") if existing else ""),
            "token_version": int(existing.get("token_version", 0)) + 1 if existing else 0,
            "updated_at": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ),
        }
        users.update_one(
            {"_id": existing["_id"]} if existing else {"username_normalized": normalized_username},
            {"$set": fields},
            upsert=not bool(existing),
        )
        self.stdout.write(
            self.style.SUCCESS(f"Administrator account '{username}' is ready.")
        )
