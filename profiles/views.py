from django.shortcuts import render, redirect
<<<<<<< HEAD
=======
from .models import CIO
>>>>>>> main
from django.contrib.auth.decorators import login_required


@login_required
def profile_view(request):
    profile = request.user.profile
<<<<<<< HEAD

    # If user has not chosen a role yet
    if not profile.role:
        return redirect('/profile/choose-role/')
    
    return render(request, 'profiles/profile.html')
=======
    
    if not profile.role:
        return redirect("profiles:choose_role")
    
    return render(request, "profiles/profile.html", {"profile": profile})

>>>>>>> main

@login_required
def choose_role(request):
    profile = request.user.profile
<<<<<<< HEAD
    
=======

>>>>>>> main
    if request.method == "POST":
        role = request.POST.get("role")
        profile.role = role
        profile.save()
<<<<<<< HEAD
        return redirect('/profile/')
    
    return render(request, 'profiles/choose_role.html')
=======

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

    query = request.GET.get('q', '')
    cios = CIO.objects.filter(created_by=request.user)
    if query:
        cios = cios.filter(name__icontains=query)

    return render(request, "profiles/exec.html", {
        'cios': cios,
        'query': query,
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
>>>>>>> main
