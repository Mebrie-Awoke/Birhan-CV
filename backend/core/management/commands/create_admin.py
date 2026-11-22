from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.hashers import make_password
from getpass import getpass
from core.mongo import collections, ensure_indexes


class Command(BaseCommand):
    help = "Create or promote a Prospira administrator in MongoDB."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)
        parser.add_argument("--password", required=False)

    def handle(self, *args, **options):
        username = options["username"].strip()
        email = options["email"].strip().lower()
        password = options["password"] or getpass("Administrator password (min 14 characters): ")
        if len(username) < 3 or len(password) < 14:
            raise CommandError("Username must be at least 3 characters and password at least 14 characters.")
        ensure_indexes()
        users = collections()["users"]
        existing = users.find_one({"$or": [{"username_normalized": username.casefold()}, {"email_normalized": email}]})
        if existing and (existing.get("username_normalized") != username.casefold() or existing.get("email_normalized") != email):
            raise CommandError("Username or email is already assigned to a different account.")
        fields = {
            "username": username, "username_normalized": username.casefold(),
            "email": email, "email_normalized": email,
            "password": make_password(password), "is_active": True,
            "is_staff": True, "is_superuser": True,
            "first_name": existing.get("first_name", "") if existing else "",
            "last_name": existing.get("last_name", "") if existing else "",
            "token_version": int(existing.get("token_version", 0)) + 1 if existing else 0,
        }
        users.update_one({"_id": existing["_id"]} if existing else {"username_normalized": username.casefold()}, {"$set": fields}, upsert=not bool(existing))
        self.stdout.write(self.style.SUCCESS(f"Administrator account '{username}' is ready."))
