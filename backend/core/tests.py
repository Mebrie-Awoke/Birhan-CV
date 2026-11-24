import mongomock
from datetime import datetime, timedelta, timezone
from rest_framework.test import APITestCase
from unittest.mock import patch

class MongoBackendAPITests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.mongo= mongomock.MongoClient(tz_aware=True)
        self.client_patch=patch("core.mongo.get_client",return_value=self.mongo)
        self.client_patch.start()
        self.addCleanup(self.client_patch.stop)
        from core.mongo import ensure_indexes
        ensure_indexes()

    def register_and_login(self,username="tester",email="tester@example.com"):
        registered=self.client.post("/api/register/",{"username":username,"email":email,"password":"Strong-Passphrase-2026!"},format="json")
        self.assertEqual(registered.status_code,201,registered.data)
        login=self.client.post("/api/token/",{"username":username,"password":"Strong-Passphrase-2026!"},format="json")
        self.assertEqual(login.status_code,200,login.data)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+login.data["access"])
        return login.data

    def test_register_login_and_authenticated_resume_crud(self):
        self.register_and_login()
        created=self.client.post("/api/resumes/",{"full_name":"Test User","email":"tester@example.com","skills_list":["Python","Django"]},format="json")
        self.assertEqual(created.status_code,201,created.data)
        self.assertEqual(created.data["skills_list"],["Python","Django"])
        resume_id=created.data["id"]
        self.assertEqual(self.client.get("/api/resumes/").status_code,200)
        updated=self.client.patch(f"/api/resumes/{resume_id}/",{"full_name":"Updated User"},format="json")
        self.assertEqual(updated.status_code,200)
        self.assertEqual(updated.data["full_name"],"Updated User")
        self.assertEqual(self.client.delete(f"/api/resumes/{resume_id}/").status_code,204)

    def test_email_and_username_uniqueness(self):
        self.register_and_login()
        response=self.client.post("/api/register/",{"username":"tester","email":"other@example.com","password":"Strong-Passphrase-2026!"},format="json")
        self.assertEqual(response.status_code,409)

    def test_profile_update_and_password_change(self):
        self.register_and_login()
        profile=self.client.patch("/api/account/profile/",{"first_name":"Mebrie"},format="json")
        self.assertEqual(profile.status_code,200)
        changed=self.client.post("/api/account/password/",{"current_password":"Strong-Passphrase-2026!","new_password":"Another-Strong-Passphrase-2026!"},format="json")
        self.assertEqual(changed.status_code,200)
        login=self.client.post("/api/token/",{"username":"tester","password":"Another-Strong-Passphrase-2026!"},format="json")
        self.assertEqual(login.status_code,200)

    def test_resume_data_is_scoped_to_owner(self):
        self.register_and_login("owner","owner@example.com")
        self.client.post("/api/resumes/",{"full_name":"Owner","email":"owner@example.com"},format="json")
        self.client.credentials()
        self.register_and_login("other","other@example.com")
        self.assertEqual(self.client.get("/api/resumes/").data,[])

    def test_regular_user_cannot_access_admin_api(self):
        self.register_and_login()
        response = self.client.get("/api/admin/overview/")
        self.assertEqual(response.status_code, 403)

    def test_staff_user_can_view_admin_overview_and_audit_log(self):
        self.register_and_login()
        self.mongo["prospira_test"].users.update_one(
            {"username_normalized": "tester"}, {"$set": {"is_staff": True}}
        )
        response = self.client.get("/api/admin/overview/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["users"], 1)
        listing = self.client.get("/api/admin/users/")
        self.assertEqual(listing.status_code, 200, listing.data)
        self.assertEqual(listing.data["count"], 1)


    def test_free_plan_feature_allowances_and_30_day_reset(self):
        from core.usage import consume_free_allowance
        now = datetime(2026, 11, 24, tzinfo=timezone.utc)
        allowed, status = consume_free_allowance("free-user", "resume_export", now)
        self.assertTrue(allowed)
        self.assertEqual(status["remaining"], 0)
        allowed, _ = consume_free_allowance("free-user", "resume_export", now + timedelta(days=1))
        self.assertFalse(allowed)
        allowed, status = consume_free_allowance("free-user", "resume_export", now + timedelta(days=31))
        self.assertTrue(allowed)
        self.assertEqual(status["remaining"], 0)

        for _ in range(2):
            allowed, _ = consume_free_allowance("free-user", "resume_analysis", now)
            self.assertTrue(allowed)
        allowed, _ = consume_free_allowance("free-user", "resume_analysis", now)
        self.assertFalse(allowed)

    def test_premium_plan_bypasses_feature_allowances(self):
        from core.usage import consume_free_allowance
        now = datetime.now(timezone.utc)
        self.mongo["prospira_test"].subscriptions.insert_one({
            "user_id": "premium-user",
            "plan": "premium",
            "current_period_end": now + timedelta(days=30),
        })
        for _ in range(8):
            allowed, status = consume_free_allowance("premium-user", "cover_letter", now)
            self.assertTrue(allowed)
            self.assertTrue(status["unlimited"])

    def test_staff_user_cannot_grant_admin_privileges(self):
        self.register_and_login()
        self.mongo.prospira.users.update_one(
            {"username_normalized": "tester"}, {"$set": {"is_staff": True}}
        )
        response = self.client.patch(
            "/api/admin/users/" + str(self.mongo["prospira_test"].users.find_one({"username_normalized": "tester"})["_id"]) + "/",
            {"is_staff": True}, format="json"
        )
        self.assertEqual(response.status_code, 403)


    def test_manual_payment_requires_admin_approval_before_premium(self):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.register_and_login()
        self.mongo["prospira_test"].system_settings.insert_one({
            "_id": "platform", "telebirr_account_name": "Prospira", "telebirr_account_number": "0911000000"
        })
        image = Image.new("RGB", (2, 2), "white")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        upload = SimpleUploadedFile("receipt.png", buffer.getvalue(), content_type="image/png")
        submitted = self.client.post("/api/billing/manual-payment/", {
            "method": "telebirr", "transaction_reference": "TEL-RECEIPT-001", "proof": upload
        }, format="multipart")
        self.assertEqual(submitted.status_code, 201, submitted.data)
        payment_id = submitted.data["payment"]["id"]
        self.assertEqual(submitted.data["payment"]["status"], "pending")
        user_doc = self.mongo["prospira_test"].users.find_one({"username_normalized": "tester"})
        user_id = str(user_doc["_id"])
        self.assertIsNone(self.mongo["prospira_test"].subscriptions.find_one({"user_id": user_id}))
        second_upload = SimpleUploadedFile("second.png", buffer.getvalue(), content_type="image/png")
        second_request = self.client.post("/api/billing/manual-payment/", {
            "method": "telebirr", "transaction_reference": "TEL-RECEIPT-002", "proof": second_upload
        }, format="multipart")
        self.assertEqual(second_request.status_code, 409)

        self.mongo["prospira_test"].users.update_one({"username_normalized": "tester"}, {"$set": {"is_staff": True}})
        approved = self.client.patch("/api/admin/payments/" + payment_id + "/", {"decision": "approve"}, format="json")
        self.assertEqual(approved.status_code, 200, approved.data)
        self.assertEqual(approved.data["status"], "approved")
        user_id = str(self.mongo["prospira_test"].users.find_one({"username_normalized": "tester"})["_id"])
        subscription = self.mongo["prospira_test"].subscriptions.find_one({"user_id": user_id})
        self.assertEqual(subscription["plan"], "premium")
        self.assertEqual(subscription["current_period_end"] - subscription["current_period_start"], timedelta(days=30))
        proof = self.client.get("/api/admin/payments/" + payment_id + "/proof/")
        self.assertEqual(proof.status_code, 404)
        reviewed_payment = self.mongo["prospira_test"].payment_transactions.find_one({"_id": __import__("bson").ObjectId(payment_id)})
        self.assertNotIn("proof_data", reviewed_payment)
        duplicate = self.client.patch("/api/admin/payments/" + payment_id + "/", {"decision": "approve"}, format="json")
        self.assertEqual(duplicate.status_code, 409)

    def test_manual_payment_reject_requires_reason_and_does_not_grant_premium(self):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.register_and_login()
        self.mongo["prospira_test"].system_settings.insert_one({
            "_id": "platform", "cbe_account_name": "Prospira", "cbe_account_number": "1000000000000"
        })
        image = Image.new("RGB", (2, 2), "white")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        upload = SimpleUploadedFile("receipt.png", buffer.getvalue(), content_type="image/png")
        submitted = self.client.post("/api/billing/manual-payment/", {
            "method": "cbe", "transaction_reference": "CBE-RECEIPT-001", "proof": upload
        }, format="multipart")
        self.assertEqual(submitted.status_code, 201, submitted.data)
        payment_id = submitted.data["payment"]["id"]
        self.mongo["prospira_test"].users.update_one({"username_normalized": "tester"}, {"$set": {"is_staff": True}})
        rejected = self.client.patch("/api/admin/payments/" + payment_id + "/", {"decision": "reject"}, format="json")
        self.assertEqual(rejected.status_code, 400)
        rejected = self.client.patch("/api/admin/payments/" + payment_id + "/", {"decision": "reject", "admin_note": "Transfer not found in receiving account."}, format="json")
        self.assertEqual(rejected.status_code, 200, rejected.data)
        self.assertEqual(rejected.data["status"], "rejected")
        user_id = str(self.mongo["prospira_test"].users.find_one({"username_normalized": "tester"})["_id"])
        self.assertIsNone(self.mongo["prospira_test"].subscriptions.find_one({"user_id": user_id}))


    def test_admin_can_ban_and_unban_user_and_ban_revokes_login(self):
        self.register_and_login("member", "member@example.com")
        user = self.mongo["prospira_test"].users.find_one({"username_normalized": "member"})
        user_id = str(user["_id"])
        self.client.credentials()
        self.register_and_login("admin", "admin@example.com")
        self.mongo["prospira_test"].users.update_one({"username_normalized": "admin"}, {"$set": {"is_staff": True}})
        banned = self.client.patch(f"/api/admin/users/{user_id}/ban/", {"banned": True, "reason": "Repeated abuse"}, format="json")
        self.assertEqual(banned.status_code, 200, banned.data)
        self.assertTrue(banned.data["is_banned"])
        login = self.client.post("/api/token/", {"username": "member", "password": "Strong-Passphrase-2026!"}, format="json")
        self.assertEqual(login.status_code, 401)
        unbanned = self.client.patch(f"/api/admin/users/{user_id}/ban/", {"banned": False}, format="json")
        self.assertEqual(unbanned.status_code, 200, unbanned.data)
        self.assertFalse(unbanned.data["is_banned"])
        login = self.client.post("/api/token/", {"username": "member", "password": "Strong-Passphrase-2026!"}, format="json")
        self.assertEqual(login.status_code, 200, login.data)

    def test_admin_can_delete_all_user_work_without_deleting_account(self):
        self.register_and_login("member", "member@example.com")
        user = self.mongo["prospira_test"].users.find_one({"username_normalized": "member"})
        user_id = str(user["_id"])
        self.mongo["prospira_test"].resumes.insert_one({"user_id": user_id, "full_name": "Mebrie Awoke"})
        self.mongo["prospira_test"].resume_analyses.insert_one({"user_id": user_id, "summary": "sample"})
        self.mongo["prospira_test"].cover_letters.insert_one({"user_id": user_id, "title": "Sample"})
        self.client.credentials()
        self.register_and_login("admin", "admin@example.com")
        self.mongo["prospira_test"].users.update_one({"username_normalized": "admin"}, {"$set": {"is_staff": True}})
        response = self.client.delete(f"/api/admin/users/{user_id}/work/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["deleted"], {"resumes": 1, "analyses": 1, "cover_letters": 1})
        self.assertIsNotNone(self.mongo["prospira_test"].users.find_one({"_id": user["_id"]}))
