from django.conf import settings
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .forms import LoginForm
from .services import (
    InvalidCredentialsError,
    TooManyLoginAttemptsError,
    authenticate_and_login,
    get_safe_redirect_url,
    logout_user,
)


@never_cache
@require_http_methods(['GET', 'POST'])
def login_view(request: HttpRequest) -> HttpResponse:
    """ログイン画面。"""
    if request.method == 'POST':
        next_url = request.POST.get('next', '')
        form = LoginForm(request.POST)
        if not form.is_valid():
            return render(
                request,
                'login_app/login.html',
                {'form': form, 'next': next_url},
                status=400,
            )

        try:
            authenticate_and_login(
                request,
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
            )
        except TooManyLoginAttemptsError as exc:
            form.add_error(None, str(exc))
            return render(
                request,
                'login_app/login.html',
                {'form': form, 'next': next_url},
                status=429,
            )
        except InvalidCredentialsError as exc:
            form.add_error(None, str(exc))
            return render(
                request,
                'login_app/login.html',
                {'form': form, 'next': next_url},
                status=401,
            )

        return HttpResponseRedirect(
            get_safe_redirect_url(request, next_url),
            status=303,
        )

    next_url = request.GET.get('next', '')
    if request.user.is_authenticated:
        return HttpResponseRedirect(get_safe_redirect_url(request, next_url))

    form = LoginForm()
    return render(
        request,
        'login_app/login.html',
        {'form': form, 'next': next_url},
    )


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    """ログアウト処理（POST専用）。"""
    logout_user(request)
    return HttpResponseRedirect(settings.LOGOUT_REDIRECT_URL, status=303)