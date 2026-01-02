from django.contrib import admin
from django.urls import path
from quizgen1 import views

urlpatterns = [
    #path("", views.dashboard, name="dashboard"),   # home/dashboard
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # Quiz Flow
    path("quiz/take/", views.take_quiz, name="take_quiz"),
    path("quiz/question/", views.quiz_question, name="quiz_question"),
    path("quiz/result/<int:attempt_id>/", views.quiz_result, name="quiz_result"),
    path("quiz/history/", views.quiz_history, name="quiz_history"),
    path("quiz/<int:quiz_id>/start/", views.start_quiz, name="start_quiz"),
    path("", views.landing, name="landing"),
    path("quiz/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("result/<int:attempt_id>/analysis/", views.result_analysis, name="result_analysis"),

    path("chatbot/", views.chatbot_api, name="chatbot_api"),

    path("admin/", admin.site.urls),
]
