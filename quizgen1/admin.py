from django import forms
from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User,Category,SubCategory,Quiz
from .forms import UserCreationForm,UserChangeForm

# Register your models here.
class UserAdmin(BaseUserAdmin):
    # The forms to add and change user instances
    form = UserChangeForm
    add_form = UserCreationForm

    # The fields to be used in displaying the User model.
    # These override the definitions on the base UserAdmin
    # that reference specific fields on auth.User.
    list_display = ["email", "name", "phone", "is_admin"]
    list_filter = ["is_admin"]
    fieldsets = [
        (None, {"fields": ["email", "password"]}),
        ("Personal info", {"fields": ["name", "phone"]}),
        ("Permissions", {"fields": ["is_admin"]}),
    ]
    # add_fieldsets is not a standard ModelAdmin attribute. UserAdmin
    # overrides get_fieldsets to use this attribute when creating a user.
    add_fieldsets = [
        (
            None,
            {
                "classes": ["wide"],
                "fields": ["email", "name", "phone", "password1", "password2"],
            },
        ),
    ]
    search_fields = ["email"]
    ordering = ["email"]
    filter_horizontal = []


class CategoryAdmin(admin.ModelAdmin):
    list_display=["name", "description"]
    search_fields=["name"]

class SubCategoryAdmin(admin.ModelAdmin):
    list_display=["name", "category"]
    search_fields=["name"]
    list_filter = ["category"]

class QuizAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "subcategory", "created_by", "created_at"]
    search_fields = ["title", "description"]
    list_filter = ["category", "subcategory"]


admin.site.register(User, UserAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(SubCategory, SubCategoryAdmin)
admin.site.unregister(Group)
admin.site.register(Quiz)