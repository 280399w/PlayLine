from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from .forms import SignupForm
from .services import EmailAlreadyExistsError, register_user


@require_http_methods(['GET', 'POST'])
def signup_view(request: HttpRequest) -> HttpResponse:
    """新規ユーザー登録画面。"""
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if not form.is_valid():
            return render(request, 'signup_app/signup.html', {'form': form}, status=400)

        try:
            register_user(
                last_name=form.cleaned_data['last_name'],
                first_name=form.cleaned_data['first_name'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
            )
        except EmailAlreadyExistsError as exc:
            form.add_error('email', str(exc))
            return render(request, 'signup_app/signup.html', {'form': form}, status=409)

        return HttpResponseRedirect(reverse('signup_app:complete'), status=303)

    form = SignupForm()
    return render(request, 'signup_app/signup.html', {'form': form})


@require_GET
def complete_view(request: HttpRequest) -> HttpResponse:
    """新規ユーザー登録完了画面。"""
    return render(request, 'signup_app/complete.html')