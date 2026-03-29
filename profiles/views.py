from django.shortcuts import render, redirect, get_object_or_404
from django.core.exceptions import FieldError
from django.urls import reverse
from .models import CIO, Profile
from django.contrib.auth.decorators import login_required


@login_required
def profile_view(request):
    profile = request.user.profile
    
    if not profile.role:
        return redirect("profiles:choose_role")
    
    return render(request, "profiles/profile.html", {"profile": profile})


@login_required
def choose_role(request):
    profile = request.user.profile

    if request.method == "POST":
        role = request.POST.get("role")
        profile.role = role
        profile.save()

        if role == "member":
            return redirect("profiles:member")

        if role == "cio":
            return redirect("profiles:exec")

    return render(request, "profiles/choose_role.html")


@login_required
def member_view(request):
    if request.user.profile.role != "member":
        return redirect("profiles:profile")

    query = request.GET.get('q', '')
    cios = CIO.objects.filter(created_by=request.user)
    if query:
        cios = cios.filter(name__icontains=query)

    return render(request, "profiles/member.html", {
        'cios': cios,
        'query': query,
    })

@login_required
def exec_view(request):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    cios = CIO.objects.filter(created_by=request.user).order_by("-created_at")
    selected_cio_id = request.GET.get("cio")

    if selected_cio_id:
        cio = cios.filter(pk=selected_cio_id).first()
    else:
        cio = cios.first()

    roster = Profile.objects.none()

    if cio:
        # Preferred schema: Profile has a ForeignKey to CIO named cio.
        try:
            roster = (
                Profile.objects.select_related("user")
                .filter(cio=cio)
                .order_by("user__last_name", "user__first_name", "user__username")
            )
        except FieldError:
            # Fallback schema: if no direct profile-to-CIO relation exists yet,
            # include the CIO creator profile so the table can still render.
            roster = (
                Profile.objects.select_related("user")
                .filter(user=cio.created_by)
                .order_by("user__last_name", "user__first_name", "user__username")
            )

    return render(request, "profiles/exec.html", {
        "cios": cios,
        "cio": cio,
        "roster": roster,
    })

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
            created_by=request.user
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