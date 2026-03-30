from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .models import CIO, Event, Membership, Profile

@login_required
def profile_view(request):
    profile = request.user.profile

    if request.method == "POST":
        action = request.POST.get("action")
        
        if action == "use_google_image":
            profile.profile_picture = None
            profile.save()
            return redirect(f"{reverse('profiles:profile')}?updated=1")
        
        if action == "upload_profile_picture":
            uploaded_file = request.FILES.get("image_upload")
            if uploaded_file:
                profile.profile_picture.save(uploaded_file.name, uploaded_file)
                profile.save()
            return redirect(f"{reverse('profiles:profile')}?updated=1")
        
    if not profile.role:
        return redirect("profiles:choose_role")
    
    google_picture_url = None
    google_account = request.user.socialaccount_set.filter(provider="google").first()
    if google_account:
        google_picture_url = google_account.extra_data.get("picture")

    if profile.profile_picture:
        profile_picture_url = profile.profile_picture.url
        print("PROFILE PIC URL:", profile_picture_url)
        has_custom_profile_image = True
    else:
        profile_picture_url = google_picture_url
        has_custom_profile_image = False
    
    return render(
        request,
        "profiles/profile.html",
        {
            "profile": profile,
            "updated": request.GET.get("updated") == "1",
            "profile_picture_url": profile_picture_url,
            "google_picture_url": google_picture_url,
            "has_custom_profile_image": has_custom_profile_image,
        },
    )


@login_required
def choose_role(request):
    profile = request.user.profile
    if request.method == "POST":
        role = request.POST.get("role")
        if role in {"member", "cio"}:
            profile.role = role
            profile.save(update_fields=["role"])
            return redirect("profiles:profile")

    return render(request, "profiles/choose_role.html")


@login_required
def member_view(request):
    if request.user.profile.role != "member":
        return redirect("profiles:profile")

    query = request.GET.get('q', '')
    cios = CIO.objects.filter(status='public').order_by("-created_at")
    if query:
        cios = cios.filter(name__icontains=query)

    memberships = Membership.objects.filter(user=request.user)
    membership_map = {m.cio_id: m.status for m in memberships}

    for cio in cios:
        cio.user_status = membership_map.get(cio.id)

    return render(request, "profiles/member.html", {
        'cios': cios,
        'query': query,
    })

@login_required
def request_join(request, cio_id):
    if request.user.profile.role != "member":
        return redirect("profiles:profile")

    if request.method == "POST":
        membership, _ = Membership.objects.get_or_create(
            user=request.user,
            cio_id=cio_id,
            defaults={"status": "pending"}
        )
        if membership.status == "rejected":
            membership.status = "pending"
            membership.save(update_fields=["status"])

    return redirect('profiles:member')

@login_required
def exec_view(request):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    cios = CIO.objects.filter(created_by=request.user).order_by("-created_at")
    query = request.GET.get("q", "")
    if query:
        cios = cios.filter(name__icontains=query)

    selected_cio_id = request.GET.get("cio")

    if selected_cio_id:
        cio = cios.filter(pk=selected_cio_id).first()
    else:
        cio = cios.first()

    memberships = (
        Membership.objects.filter(cio__in=cios, status="pending")
        .select_related("user", "cio")
        .order_by("cio__name", "user__username")
    )

    roster = Profile.objects.none()

    if cio:
        approved_user_ids = Membership.objects.filter(
            cio=cio,
            status="approved",
        ).values_list("user_id", flat=True)

        roster = (
            Profile.objects.select_related("user")
            .filter(user_id__in=approved_user_ids)
            .order_by("user__last_name", "user__first_name", "user__username")
        )

    return render(request, "profiles/exec.html", {
        "cios": cios,
        "cio": cio,
        "query": query,
        "memberships": memberships,
        "roster": roster,
    })

@login_required
def approve_membership(request, membership_id):
    membership = get_object_or_404(Membership, id=membership_id)

    if membership.cio.created_by != request.user:
        return redirect("profiles:profile")

    membership.status = "approved"
    membership.save()

    return redirect("profiles:exec")


@login_required
def reject_membership(request, membership_id):
    membership = get_object_or_404(Membership, id=membership_id)

    if membership.cio.created_by != request.user:
        return redirect("profiles:profile")

    membership.status = "rejected"
    membership.save()

    return redirect("profiles:exec")

@login_required
def create_cio(request):
    if request.user.profile.role != "cio":
        return redirect("profiles:exec")

    if request.method == "POST":
        name = request.POST.get("name")
        description = request.POST.get("description")
        CIO.objects.create(
            name=name,
            description=description,
            created_by=request.user,
            status="hidden",
        )
        return redirect("profiles:exec")

    return render(request, "profiles/create_cio.html")

@login_required
def cio_settings_redirect(request):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    first_cio = CIO.objects.filter(created_by=request.user).order_by("-created_at").first()
    if not first_cio:
        return redirect("profiles:exec")

    return redirect("profiles:cio_settings", cio_id=first_cio.id)


@login_required
def cio_settings_view(request, cio_id):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    cio = get_object_or_404(CIO, pk=cio_id, created_by=request.user)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "delete":
            cio.delete()
            return redirect("profiles:exec")

        if action == "save":
            cio.name = request.POST.get("name", "").strip()
            cio.description = request.POST.get("description", "").strip()
            cio.status = request.POST.get("status", "hidden")

            if not cio.name:
                return render(
                    request,
                    "profiles/cio_settings.html",
                    {
                        "cio": cio,
                        "error": "CIO name is required.",
                    },
                )

            valid_statuses = {"public", "hidden"}
            if cio.status not in valid_statuses:
                cio.status = "hidden"

            cio.save()
            return redirect(f"{reverse('profiles:exec')}?cio={cio.id}")

    return render(request, "profiles/cio_settings.html", {"cio": cio})


@login_required
def cio_detail(request, cio_id):
    cio = get_object_or_404(CIO, id=cio_id)
    is_cio_owner = (
        request.user.profile.role == "cio"
        and request.user == cio.created_by
    )

    if not is_cio_owner:
        membership = Membership.objects.filter(
            user=request.user,
            cio=cio,
            status="approved",
        ).first()

        if not membership:
            if request.user.profile.role != "member":
                return redirect("profiles:profile")
            return redirect("profiles:member")

    events = Event.objects.filter(cio=cio).order_by("date")

    return render(request, "profiles/cio_detail.html", {
        "cio": cio,
        "events": events,
        "can_manage_cio": is_cio_owner,
    })


@login_required
def create_event(request, cio_id):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    cio = get_object_or_404(CIO, id=cio_id)

    if cio.created_by != request.user:
        return redirect("profiles:exec")

    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        date = request.POST.get("date")

        if not title or not date:
            return render(
                request,
                "profiles/create_event.html",
                {
                    "cio": cio,
                    "error": "Title and date are required.",
                },
            )

        event_date = datetime.fromisoformat(date)

        Event.objects.create(
            title=title,
            description=description,
            date=event_date,
            cio=cio,
        )

        return redirect("profiles:cio_detail", cio_id=cio.id)

    return render(request, "profiles/create_event.html", {"cio": cio})
