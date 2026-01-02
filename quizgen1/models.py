from django.db import models
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser
from .managers import UserManager
from django.conf import settings

# Create your models here.
class User(AbstractBaseUser):
    email = models.EmailField(
        verbose_name="email address",
        max_length=255,
        unique=True,
    )
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name","phone"]

    def __str__(self):
        return self.email

    def has_perm(self, perm, obj=None):
        "Does the user have a specific permission?"
        # Simplest possible answer: Yes, always
        return True

    def has_module_perms(self, app_label):
        "Does the user have permissions to view the app `app_label`?"
        # Simplest possible answer: Yes, always
        return True

    @property
    def is_staff(self):
        "Is the user a member of staff?"
        # Simplest possible answer: All admins are staff
        return self.is_admin
    
class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
    
class Category(BaseModel):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

class SubCategory(BaseModel):
    name = models.CharField(max_length=100)
    category=models.ForeignKey(Category,related_name='subcategories', on_delete=models.CASCADE)

    def __str__(self):
        return self.name
    
class Quiz(BaseModel):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, related_name="quizzes", on_delete=models.CASCADE)
    subcategory = models.ForeignKey(SubCategory, related_name="quizzes", on_delete=models.CASCADE)

    def __str__(self):
        return self.title
    
class Question(BaseModel):
    ANSWER_CHOICES = [
        ("A", "option_a"),
        ("B", "option_b"),
        ("C", "option_c"),
        ("d", "optiom_d"),
    ]

    quiz = models.ForeignKey(Quiz, related_name='questions', on_delete=models.CASCADE)
    text = models.TextField()

    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)

    correct_answer = models.CharField(choices=ANSWER_CHOICES, max_length=1)

    def __str__(self):
        return self.text
    
class QuizHistory(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quiz_histories')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='quiz_histories')
    score = models.FloatField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    complted_at = models.DateTimeField(null=True, blank=True)

class UserAnswer(BaseModel):
    ANSWER_CHOICES = [
        ("A", "option_a"),
        ("B", "option_b"),
        ("C", "option_c"),
        ("d", "optiom_d"),
    ]

    history = models.ForeignKey(QuizHistory, related_name='user_answers', on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.CharField(choices=ANSWER_CHOICES, max_length=1)
    is_correct = models.BooleanField(default=False)

class QuizAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    category = models.CharField(max_length=100)
    subcategory = models.CharField(max_length=100)
    num_questions = models.IntegerField()
    score = models.IntegerField(default=0)   # NEW
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email} - {self.category}/{self.subcategory} ({self.created_at})"


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(QuizAttempt, related_name="questions", on_delete=models.CASCADE)
    question = models.TextField()
    options = models.JSONField()  # store MCQ options
    answer = models.CharField(max_length=255)  # correct answer
    user_answer = models.CharField(max_length=255, blank=True, null=True)  # ✅ new field

    def __str__(self):
        return self.question[:50]

