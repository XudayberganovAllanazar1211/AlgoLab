"""Regression tests: security throttles and Uzbek error messages."""
from unittest import mock

from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from core.testutils import PASSWORD, APITest, make_user


class AuthThrottleTests(APITest):
    def test_login_is_rate_limited(self):
        make_user("alice")
        with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"auth": "3/min"}):
            codes = [
                self.client.post("/api/auth/login/", {"username": "alice", "password": "wrong"}, format="json").status_code
                for _ in range(4)
            ]
            # Even the correct password is refused once the limit is reached.
            blocked = self.client.post("/api/auth/login/", {"username": "alice", "password": PASSWORD}, format="json")
        self.assertEqual(codes, [401, 401, 401, 429])
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("soniyadan keyin", blocked.data["detail"])

    def test_registration_is_rate_limited(self):
        with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"auth": "1/min"}):
            self.client.post("/api/auth/register/", {}, format="json")
            res = self.client.post("/api/auth/register/", {}, format="json")
        self.assertEqual(res.status_code, 429)


class UzbekErrorTests(APITest):
    def test_invalid_token_message_is_plain_uzbek(self):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION="Bearer garbage")
        res = client.get("/api/auth/me/")
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.data["detail"], "Sessiya muddati tugagan yoki token yaroqsiz. Qaytadan kiring.")

    def test_framework_errors_are_translated(self):
        self.assertEqual(self.client.delete("/api/problems/").data["detail"], "Bu so'rov usuli qo'llab-quvvatlanmaydi.")
        bad_json = self.client.post("/api/auth/login/", "{bad", content_type="application/json")
        self.assertEqual(bad_json.data["detail"], "So'rov ma'lumotlari noto'g'ri formatda.")
        self.assertEqual(self.client.get("/api/auth/me/").data["detail"], "Bu amal uchun tizimga kiring.")
        self.assertEqual(self.client.get("/api/problems/AL999/").data["detail"], "Topilmadi.")

    def test_view_specific_messages_are_kept(self):
        res = self.client.post("/api/auth/login/", {"username": "ghost", "password": "x"}, format="json")
        self.assertEqual(res.data["detail"], "Foydalanuvchi nomi yoki parol noto'g'ri.")
