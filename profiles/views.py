from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required


@login_required
def profile_view(request):
    profile = request.user.profile

    if not profile.role:
        return redirect("profiles:choose_role")

    if profile.role == "member":
        return redirect("profiles:member")

    if profile.role == "cio":
        return redirect("profiles:exec")

    return render(request, "profiles/profile.html")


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

    return render(request, "profiles/member.html")


@login_required
def exec_view(request):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    return render(request, "profiles/exec.html")