from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Profile

@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    # If user has not chosen a role yet
    if not profile.role:
        return redirect('/profile/choose-role/')
    return render(request, 'profiles/profile.html', {'profile': profile})

@login_required
def choose_role(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        role = request.POST.get("role")
        valid_roles = {choice[0] for choice in Profile.ROLE_CHOICES}


        if role in valid_roles:
            profile.role = role
            profile.save()

            if role == "member":
                return redirect("profiles:member")
            return redirect("profiles:profile")

    return render(request, 'profiles/choose_role.html')

@login_required
def member_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if profile.role != "member":
        return redirect("profiles:profile")


    return render(request, 'profiles/member.html')

@login_required
def exec_view(request):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    return render(request, "profiles/exec.html")

