from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Conversation


def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            return render(request, 'chat/register.html', {'error': 'Ce nom est déjà pris.'})

        user = User.objects.create_user(username=username, password=password)
        login(request, user)
        return redirect('conversation_list')

    return render(request, 'chat/register.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('conversation_list')
        else:
            return render(request, 'chat/login.html', {'error': 'Identifiants incorrects.'})

    return render(request, 'chat/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def conversation_list(request):
    conversations = request.user.conversations.all()
    return render(request, 'chat/conversation_list.html', {'conversations': conversations})


@login_required
def start_conversation(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        other_user = User.objects.filter(username=username).first()

        if not other_user:
            return render(request, 'chat/conversation_list.html', {
                'conversations': request.user.conversations.all(),
                'error': "Cet utilisateur n'existe pas."
            })

        if other_user == request.user:
            return render(request, 'chat/conversation_list.html', {
                'conversations': request.user.conversations.all(),
                'error': "Tu ne peux pas discuter avec toi-même."
            })

        conversation = Conversation.objects.filter(
            is_group=False, participants=request.user
        ).filter(participants=other_user).first()

        if not conversation:
            conversation = Conversation.objects.create(is_group=False)
            conversation.participants.add(request.user, other_user)

        return redirect('room', conversation_id=conversation.id)

    return redirect('conversation_list')


@login_required
def room(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)

    if request.user not in conversation.participants.all():
        return redirect('conversation_list')

    return render(request, 'chat/room.html', {'conversation_id': conversation_id})