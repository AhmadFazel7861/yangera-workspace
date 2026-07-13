from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.constants import MANAGEMENT_ROLES
from apps.accounts.decorators import role_required

from .forms import ArticleForm, CategoryForm
from .models import Article, ArticleRevision, Category


@login_required
def article_list(request):
    articles = Article.objects.filter(is_published=True).select_related("category", "created_by")

    search_query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "")

    if search_query:
        articles = articles.filter(Q(title__icontains=search_query) | Q(content__icontains=search_query))

    if category_slug:
        articles = articles.filter(category__slug=category_slug)

    categories = Category.objects.all()

    return render(request, "wiki/article_list.html", {
        "articles": articles,
        "categories": categories,
        "search_query": search_query,
        "category_slug": category_slug,
    })


@login_required
def article_detail(request, slug):
    article = get_object_or_404(Article, slug=slug)
    if not article.is_published and not (request.user.is_admin or request.user.is_super_admin or article.created_by_id == request.user.id):
        messages.error(request, "This article is not published.")
        return redirect("article_list")

    return render(request, "wiki/article_detail.html", {"article": article})


@login_required
@role_required(*MANAGEMENT_ROLES)
def article_create(request):
    if request.method == "POST":
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.created_by = request.user
            article.save()
            ArticleRevision.objects.create(article=article, content_snapshot=article.content, edited_by=request.user)
            messages.success(request, f"Article '{article.title}' created.")
            return redirect("article_detail", slug=article.slug)
    else:
        form = ArticleForm()

    categories_exist = Category.objects.exists()
    return render(request, "wiki/article_form.html", {"form": form, "mode": "create", "categories_exist": categories_exist})


@login_required
@role_required(*MANAGEMENT_ROLES)
def article_update(request, slug):
    article = get_object_or_404(Article, slug=slug)

    if request.method == "POST":
        form = ArticleForm(request.POST, instance=article)
        if form.is_valid():
            updated_article = form.save()
            ArticleRevision.objects.create(article=updated_article, content_snapshot=updated_article.content, edited_by=request.user)
            messages.success(request, "Article updated.")
            return redirect("article_detail", slug=updated_article.slug)
    else:
        form = ArticleForm(instance=article)

    return render(request, "wiki/article_form.html", {"form": form, "mode": "edit", "article": article, "categories_exist": True})


@login_required
@role_required(*MANAGEMENT_ROLES)
def article_history(request, slug):
    article = get_object_or_404(Article, slug=slug)
    revisions = article.revisions.select_related("edited_by")
    return render(request, "wiki/article_history.html", {"article": article, "revisions": revisions})


@login_required
@role_required(*MANAGEMENT_ROLES)
def article_restore_revision(request, slug, revision_id):
    article = get_object_or_404(Article, slug=slug)
    revision = get_object_or_404(ArticleRevision, id=revision_id, article=article)

    article.content = revision.content_snapshot
    article.save()
    ArticleRevision.objects.create(
        article=article,
        content_snapshot=article.content,
        edited_by=request.user,
    )

    messages.success(request, f"Restored version from {revision.created_at.strftime('%b %d, %Y %H:%M')}.")
    return redirect("article_detail", slug=article.slug)


@login_required
@role_required(*MANAGEMENT_ROLES)
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created.")
    return redirect("article_create")