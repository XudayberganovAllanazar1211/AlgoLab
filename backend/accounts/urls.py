from django.urls import path

from . import views

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/refresh/", views.RefreshView.as_view(), name="token-refresh"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
    path("auth/me/", views.MeView.as_view(), name="me"),
    path("auth/me/avatar/", views.AvatarView.as_view(), name="me-avatar"),
    path("auth/change-password/", views.ChangePasswordView.as_view(), name="change-password"),
    path("users/search/", views.UserSearchView.as_view(), name="user-search"),
    path("users/<str:username>/", views.UserProfileView.as_view(), name="user-profile"),
]
