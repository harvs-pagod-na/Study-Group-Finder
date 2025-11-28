from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .models import StudyGroup, GroupMember, Post, Comment, UserProfile
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .serializers import StudyGroupSerializer  # Ensure this exists

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('group_list')
    else:
        form = UserCreationForm()
    return render(request, 'groups/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('group_list')
    return render(request, 'groups/login.html')

@login_required
def profile(request):  # Ensure this is added
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        profile.bio = request.POST.get('bio', '')
        profile.save()
        messages.success(request, 'Profile updated!')
    return render(request, 'groups/profile.html', {'profile': profile})

@login_required
def group_list(request):
    groups = StudyGroup.objects.all()
    query = request.GET.get('q')
    if query:
        groups = groups.filter(subject__icontains=query)
    return render(request, 'groups/group_list.html', {'groups': groups})

@login_required
def create_group(request):
    if request.method == 'POST':
        name = request.POST['name']
        subject = request.POST['subject']
        description = request.POST['description']
        StudyGroup.objects.create(name=name, subject=subject, description=description, creator=request.user)
        return redirect('group_list')
    return render(request, 'groups/create_group.html')

@login_required
def join_group(request, group_id):
    group = get_object_or_404(StudyGroup, id=group_id)
    GroupMember.objects.get_or_create(group=group, user=request.user)
    messages.success(request, f'Joined {group.name}!')
    return redirect('group_list')

@login_required
def group_detail(request, group_id):  # Ensure this is added
    group = get_object_or_404(StudyGroup, id=group_id)
    posts = Post.objects.filter(group=group).order_by('-created_at')
    members = GroupMember.objects.filter(group=group)
    is_member = GroupMember.objects.filter(group=group, user=request.user).exists()
    return render(request, 'groups/group_detail.html', {
        'group': group, 'posts': posts, 'members': members, 'is_member': is_member
    })

@login_required
def create_post(request, group_id):  # Ensure this is added
    group = get_object_or_404(StudyGroup, id=group_id)
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            Post.objects.create(group=group, author=request.user, content=content)
            messages.success(request, 'Post created!')
    return redirect('group_detail', group_id=group_id)

@login_required
def like_post(request, post_id):  # Ensure this is added
    post = get_object_or_404(Post, id=post_id)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True
    return JsonResponse({'liked': liked, 'likes_count': post.likes.count()})

@login_required
def add_comment(request, post_id):  # Ensure this is added
    post = get_object_or_404(Post, id=post_id)
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            Comment.objects.create(post=post, author=request.user, content=content)
    return redirect('group_detail', group_id=post.group.id)

# API ViewSet for mobile app support
class StudyGroupViewSet(viewsets.ModelViewSet):
    queryset = StudyGroup.objects.all()
    serializer_class = StudyGroupSerializer
    permission_classes = [IsAuthenticated]