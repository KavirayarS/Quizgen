
# Create your views here.
import os, json
import google.generativeai as genai
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponseForbidden, JsonResponse
from .models import QuizAttempt, QuizQuestion, QuizHistory
from .forms import QuizForm, LoginForm, UserCreationForm
from .gemini_utils import generate_quiz, chatbot_response
from django.contrib import messages
from django.http import HttpResponse
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Sum
# Configure Gemini API
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

@login_required
def dashboard(request):
    return render(request, "quizgen1/dashboard.html")


# ---------- AUTH ----------
def signup_view(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("take_quiz")
    else:
        form = UserCreationForm()
    return render(request, "quizgen1/signup.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("dashboard")
    else:
        form = AuthenticationForm()

    return render(request, "quizgen1/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("login")


# ---------- QUIZ ----------
@login_required
def take_quiz(request):
    if request.method == "POST":
        category = request.POST.get("category")
        subcategory = request.POST.get("subcategory")
        num_questions = int(request.POST.get("num_questions", 5))

        questions = generate_quiz(category, subcategory, num_questions)

        # Store in session
        request.session["questions"] = questions
        request.session["current_index"] = 0
        request.session["answers"] = []
        request.session["category"] = category
        request.session["subcategory"] = subcategory

        return redirect("quiz_question")

    return render(request, "quizgen1/take_quiz.html")


@login_required
def start_quiz(request, quiz_id):
    quiz = QuizAttempt.objects.get(id=quiz_id, user=request.user)
    request.session["quiz_id"] = quiz.id
    request.session["current_q"] = 0
    request.session["score"] = 0
    return redirect("quiz_question")


@login_required
def quiz_question(request):
    questions = request.session.get("questions", [])
    index = request.session.get("current_index", 0)
    answers = request.session.get("answers", [])

    # ✅ If quiz is finished
    if index >= len(questions):
        category = request.session.get("category", "N/A")
        subcategory = request.session.get("subcategory", "N/A")
        answers = request.session.get("answers", [])
        total = len(answers)
        score = sum(1 for ans in answers if ans["selected"] == ans["correct"])

        # Save attempt
        attempt = QuizAttempt.objects.create(
            user=request.user,
            category=category,
            subcategory=subcategory,
            num_questions=total,
            score=score,
        )

        # ✅ Save each question and user’s answer
        for i, q in enumerate(questions):
            user_ans = answers[i]["selected"] if i < len(answers) else None
            QuizQuestion.objects.create(
                quiz=attempt,
                question=q["question"],
                options=q["options"],   # JSONField
                answer=q["answer"],     # correct answer
                user_answer=user_ans    # new field we added
            )

        # Clear session
        for key in ["questions", "current_index", "answers", "category", "subcategory"]:
            request.session.pop(key, None)

        return redirect("quiz_result", attempt_id=attempt.id)

    # ✅ If quiz is ongoing
    if request.method == "POST":
        selected = request.POST.get("answer")
        correct = questions[index]["answer"]

        # Store in session
        answers.append({"selected": selected, "correct": correct})
        request.session["answers"] = answers
        request.session["current_index"] = index + 1

        return redirect("quiz_question")

    # ✅ Show current question
    question = questions[index]
    return render(request, "quizgen1/quiz_question.html", {
        "question": question["question"],
        "options": question["options"],
        "index": index + 1,
        "total": len(questions),
    })




@login_required
def quiz_result(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)

    return render(request, "quizgen1/quiz_result.html", {
        "attempt": attempt,
        "score": attempt.score,
        "total": attempt.num_questions,
    })



@login_required
def quiz_history(request):
    # Fetch all quiz attempts for the current user
    attempts = QuizAttempt.objects.filter(user=request.user).order_by("-created_at")

    # Count total questions answered across all attempts
    total_questions_answered = attempts.aggregate(total=Sum("num_questions"))["total"] or 0

    return render(request, "quizgen1/quiz_history.html", {
        "attempts": attempts,
        "total_questions_answered": total_questions_answered,
    })



def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # log in the user right after signup
            return redirect("dashboard")
    else:
        form = UserCreationForm()
    return render(request, "quizgen1/signup.html", {"form": form})


def landing(request):
    return render(request, "quizgen1/landing.html")

@login_required
def profile(request):
    user = request.user
    quiz_history = QuizAttempt.objects.filter(user=user).order_by("created_at")

    # Safely calculate percentage scores
    scores = [
        (qh.score / qh.num_questions) * 100 if qh.num_questions > 0 else 0
        for qh in quiz_history
    ]
    dates = [qh.created_at.strftime("%Y-%m-%d") for qh in quiz_history]

    # Totals for doughnut chart
    total_correct = sum(qh.score for qh in quiz_history)
    total_questions = sum(qh.num_questions for qh in quiz_history)
    total_wrong = total_questions - total_correct
    total_unanswered = 0  # if you track unanswered separately, update here

    context = {
        "user": user,
        "quiz_history": quiz_history,
        "scores": json.dumps(scores),
        "dates": json.dumps(dates),
        "total_correct": total_correct,
        "total_wrong": total_wrong,
        "total_unanswered": total_unanswered,
    }
    return render(request, "quizgen1/profile.html", context)

@login_required
def result_analysis(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)
    questions = attempt.questions.all()  # related_name="questions"

    return render(request, "quizgen1/result_analysis.html", {
        "attempt": attempt,
        "questions": questions,
    })

@login_required
def chatbot_api(request):
    if request.method == "POST":
        try:
            # ✅ Parse JSON body
            body = json.loads(request.body.decode("utf-8"))
            query = body.get("query", "").strip()

            if not query:
                return JsonResponse({"reply": "Please enter a question."}, status=400)

            user = request.user

            # ✅ Order by latest attempt (fix: use 'complted_at')
            history = QuizHistory.objects.filter(user=user).order_by("-complted_at")[:5]

            if history.exists():
                db_context = [
                    f"Quiz: {h.quiz}, "
                    f"Score: {h.score}/{h.total_questions}, "
                    f"Correct: {h.correct_answers}, "
                    f"Completed: {h.complted_at}"
                    for h in history
                ]
                db_context_text = "\n".join(db_context)
            else:
                db_context_text = "No quiz history found for this user."

            # ✅ Call Gemini
            answer = chatbot_response(query, user=user.name, db_context=db_context_text)

            return JsonResponse({"reply": answer})

        except json.JSONDecodeError:
            return JsonResponse({"reply": "Invalid request format. Expecting JSON."}, status=400)
        except Exception as e:
            return JsonResponse({"reply": f"An error occurred: {str(e)}"}, status=500)

    return JsonResponse({"reply": "Only POST requests are allowed."}, status=405)