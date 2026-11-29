from .models import Entry


def navigation(request):
    """Expose only the signed-in user's contests on every page."""
    contests = Entry.objects.none()
    if request.user.is_authenticated:
        contests = Entry.objects.filter(
            owner=request.user, kind="contest", parent=None
        ).only("id", "title").order_by("title")
    return {"navigation_contests": contests}
