from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from accounts.models import UserProfile, rank_for
from core.testutils import PASSWORD, APITest, make_user

User = get_user_model()


class RegistrationTests(APITest):
    def register(self, **overrides):
        data = {"username": "newbie", "email": "newbie@example.com", "password": "Strong-pass-99", "password_confirm": "Strong-pass-99"}
        data.update(overrides)
        return self.client.post("/api/auth/register/", data, format="json")

    def test_register_creates_user_profile_and_tokens(self):
        res = self.register()
        self.assertEqual(res.status_code, 201, res.content)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        user = User.objects.get(username="newbie")
        self.assertTrue(user.check_password("Strong-pass-99"))
        self.assertNotEqual(user.password, "Strong-pass-99")  # hashed
        self.assertTrue(UserProfile.objects.filter(user=user, rating=1400).exists())

    def test_username_must_be_unique_case_insensitive(self):
        make_user("Taken")
        res = self.register(username="taken")
        self.assertEqual(res.status_code, 400)
        self.assertIn("username", res.data["errors"])

    def test_email_unique_and_valid(self):
        make_user("bob")
        self.assertIn("email", self.register(email="BOB@example.com").data["errors"])
        self.assertIn("email", self.register(email="not-an-email").data["errors"])

    def test_password_rules(self):
        self.assertIn("password_confirm", self.register(password_confirm="Other-pass-99").data["errors"])
        self.assertIn("password", self.register(password="123", password_confirm="123").data["errors"])
        self.assertIn("password", self.register(password="12345678901", password_confirm="12345678901").data["errors"])

    def test_invalid_username_characters(self):
        self.assertIn("username", self.register(username="bad name!").data["errors"])

    def test_error_messages_are_in_uzbek(self):
        res = self.register(username="")
        self.assertEqual(res.data["errors"]["username"][0], "Foydalanuvchi nomini kiriting.")


class LoginTests(APITest):
    def setUp(self):
        self.user = make_user("alice")

    def test_login_with_username_or_email(self):
        for login in ("alice", "ALICE", "alice@example.com"):
            res = self.client.post("/api/auth/login/", {"username": login, "password": PASSWORD}, format="json")
            self.assertEqual(res.status_code, 200, (login, res.content))
            self.assertEqual(res.data["user"]["username"], "alice")

    def test_wrong_password(self):
        res = self.client.post("/api/auth/login/", {"username": "alice", "password": "nope"}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_refresh_and_logout_blacklists_token(self):
        tokens = self.client.post("/api/auth/login/", {"username": "alice", "password": PASSWORD}, format="json").data
        refreshed = self.client.post("/api/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(refreshed.status_code, 200)
        new_refresh = refreshed.data["refresh"]
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": new_refresh}, format="json").status_code, 204)
        again = self.client.post("/api/auth/refresh/", {"refresh": new_refresh}, format="json")
        self.assertEqual(again.status_code, 401)

    def test_me_requires_authentication(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)
        client = APIClient()
        token = self.client.post("/api/auth/login/", {"username": "alice", "password": PASSWORD}, format="json").data["access"]
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        res = client.get("/api/auth/me/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["email"], "alice@example.com")


class ProfileTests(APITest):
    def setUp(self):
        self.user = make_user("alice")

    def test_update_profile(self):
        res = self.auth(self.user).patch("/api/auth/me/", {"full_name": "Alisa", "city": "Toshkent"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.city, "Toshkent")

    def test_rating_cannot_be_changed_through_profile_api(self):
        self.auth(self.user).patch("/api/auth/me/", {"rating": 3000}, format="json")
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.rating, 1400)

    def test_email_change_must_be_unique(self):
        make_user("bob")
        res = self.auth(self.user).patch("/api/auth/me/", {"email": "bob@example.com"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_change_password(self):
        client = self.auth(self.user)
        bad = client.post("/api/auth/change-password/", {"old_password": "wrong", "new_password": "Another-pass-77", "new_password_confirm": "Another-pass-77"}, format="json")
        self.assertEqual(bad.status_code, 400)
        ok = client.post("/api/auth/change-password/", {"old_password": PASSWORD, "new_password": "Another-pass-77", "new_password_confirm": "Another-pass-77"}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Another-pass-77"))

    def test_public_profile(self):
        res = self.client.get("/api/users/ALICE/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["username"], "alice")
        self.assertNotIn("email", res.data)
        self.assertEqual(res.data["rank"], "Reytingsiz")
        self.assertEqual(self.client.get("/api/users/ghost/").status_code, 404)

    def test_rank_titles(self):
        self.assertEqual(rank_for(1100)[1], "newbie")
        self.assertEqual(rank_for(1400)[1], "specialist")
        self.assertEqual(rank_for(2450)[1], "grandmaster")
        self.assertEqual(rank_for(1500, rated=False)[1], "unrated")
