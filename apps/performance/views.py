from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.constants import ADMIN_ROLES, MANAGEMENT_ROLES
from apps.accounts.decorators import role_required
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .forms import PerformanceReviewForm, ReviewCycleForm
from .models import PerformanceReview, ReviewCycle


@login_required
@role_required(*ADMIN_ROLES)
def cycle_list(request):
    cycles = ReviewCycle.objects.all()
    return render(request, "performance/cycle_list.html", {"cycles": cycles})


@login_required
@role_required(*ADMIN_ROLES)
def cycle_create(request):
    if request.method == "POST":
        form = ReviewCycleForm(request.POST)
        if form.is_valid():
            cycle = form.save()
            messages.success(request, f"Review cycle '{cycle.name}' created.")
            return redirect("cycle_list")
    else:
        form = ReviewCycleForm()

    return render(request, "performance/cycle_form.html", {"form": form})


@login_required
@role_required(*MANAGEMENT_ROLES)
def review_create(request, cycle_id):
    cycle = get_object_or_404(ReviewCycle, id=cycle_id)

    if request.method == "POST":
        form = PerformanceReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.cycle = cycle
            review.reviewer = request.user
            review.save()

            create_notification(
                recipient=review.employee,
                title=f"New performance review — {cycle.name}",
                message="Your manager has completed your performance review.",
                category=Notification.Category.GENERAL,
                link=f"/performance/reviews/{review.id}/",
                related_object=review,
            )

            messages.success(request, f"Review submitted for {review.employee.get_full_name() or review.employee.username}.")
            return redirect("cycle_list")
    else:
        form = PerformanceReviewForm()

    return render(request, "performance/review_form.html", {"form": form, "cycle": cycle})


@login_required
def review_detail(request, review_id):
    review = get_object_or_404(PerformanceReview, id=review_id)

    is_owner = review.employee_id == request.user.id
    is_privileged = request.user.is_admin or request.user.is_super_admin or review.reviewer_id == request.user.id

    if not is_owner and not is_privileged:
        messages.error(request, "You don't have access to this review.")
        return redirect("my_reviews")

    if request.method == "POST" and is_owner and not review.acknowledged_by_employee:
        review.acknowledged_by_employee = True
        review.acknowledged_at = timezone.now()
        review.save(update_fields=["acknowledged_by_employee", "acknowledged_at"])
        messages.success(request, "Review acknowledged.")
        return redirect("review_detail", review_id=review.id)

    return render(request, "performance/review_detail.html", {"review": review, "is_owner": is_owner})


@login_required
def my_reviews(request):
    reviews = PerformanceReview.objects.filter(employee=request.user).select_related("cycle", "reviewer")
    return render(request, "performance/my_reviews.html", {"reviews": reviews})

from apps.accounts.constants import SUPER_ADMIN_ONLY


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def review_update(request, review_id):
    review = get_object_or_404(PerformanceReview, id=review_id)

    if request.method == "POST":
        form = PerformanceReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, "Review updated.")
            return redirect("review_detail", review_id=review.id)
    else:
        form = PerformanceReviewForm(instance=review)

    return render(request, "performance/review_form.html", {"form": form, "cycle": review.cycle, "mode": "edit"})


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def review_delete(request, review_id):
    review = get_object_or_404(PerformanceReview, id=review_id)
    employee_name = review.employee.get_full_name() or review.employee.username
    review.delete()
    messages.success(request, f"Review for {employee_name} deleted.")
    return redirect("cycle_list")