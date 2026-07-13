from django.contrib import admin

from .models import Article, ArticleRevision, Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")


class ArticleRevisionInline(admin.TabularInline):
    model = ArticleRevision
    extra = 0
    readonly_fields = ("edited_by", "created_at")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "created_by", "is_published", "updated_at")
    list_filter = ("category", "is_published")
    search_fields = ("title", "content")
    inlines = [ArticleRevisionInline]