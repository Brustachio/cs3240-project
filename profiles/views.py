from django.shortcuts import render, redirect
from .models import CIO, Membership, Event
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404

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
    cios = CIO.objects.filter(status='active')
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

def request_join(request, cio_id):
    if request.method == "POST":
        Membership.objects.get_or_create(
            user=request.user,
            cio_id=cio_id,
            defaults={"status": "pending"}
        )
    return redirect('profiles:member')

@login_required
def exec_view(request):
    if request.user.profile.role != "cio":
        return redirect("profiles:profile")

    query = request.GET.get('q', '')
    my_cios = CIO.objects.filter(created_by=request.user)
    if query:
        my_cios = my_cios.filter(name__icontains=query)

    memberships = Membership.objects.filter(
        cio__in=my_cios,
        status="pending"
    ).select_related("user", "cio")

    return render(request, "profiles/exec.html", {
        'my_cios': my_cios,
        'query': query,
        'memberships': memberships,
    })

def approve_membership(request, membership_id):
    membership = get_object_or_404(Membership, id=membership_id)

    if membership.cio.created_by != request.user:
        return redirect("profiles:profile")

    membership.status = "approved"
    membership.save()

    return redirect("profiles:exec")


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
            created_by=request.user
        )
        return redirect("profiles:exec")

    return render(request, "profiles/create_cio.html")

def cio_detail(request, cio_id):
    cio = get_object_or_404(CIO, id=cio_id)

    membership = Membership.objects.filter(
        user = request.user,
        cio = cio,
        status = "approved"
    ).first()

    if not membership:
        return redirect("profiles:member")
    
    events = Event.objects.filter(cio=cio)

    return render(request, "profiles/cio_detail.html", {
        "cio": cio,
        "events": events
    })

def create_event(request, cio_id):
    cio = get_object_or_404(CIO, id=cio_id)

    if cio.created_by != request.user:
        return redirect("profiles:exec")

    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        date = request.POST.get("date")

        Event.objects.create(
            title=title,
            description=description,
            date=date,
            cio=cio
        )

        return redirect("profiles:cio_detail", cio_id=cio.id)

    return render(request, "profiles/create_event.html", {"cio": cio})