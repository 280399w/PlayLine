from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods

from .forms import PasswordResetConfirmForm, PasswordResetRequestForm
from .services import (
    InvalidResetTokenError,
    TooManyResetAttemptsError,
    get_valid_user_for_token,
    handle_invalid_token_attempt,
    request_password_reset,
    reset_password_with_token,
)


@never_cache
@require_http_methods(['GET', 'POST'])
def request_view(request: HttpRequest) -> HttpResponse:
    """パスワード再設定メール送信申請画面。"""
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if not form.is_valid():
            return render(
                request,
                'passreset_app/request.html',
                {'form': form},
                status=400,
            )

        try:
            request_password_reset(request, email=form.cleaned_data['email'])
        except TooManyResetAttemptsError as exc:
            form.add_error(None, str(exc))
            return render(
                request,
                'passreset_app/request.html',
                {'form': form},
                status=429,
            )

        return HttpResponseRedirect(reverse('passreset_app:done'), status=303)

    form = PasswordResetRequestForm()
    return render(request, 'passreset_app/request.html', {'form': form})


@require_GET
def done_view(request: HttpRequest) -> HttpResponse:
    """再設定メール送信受付完了画面（登録有無に関わらず同一内容を表示）。"""
    return render(request, 'passreset_app/done.html')


@sensitive_post_parameters('new_password', 'new_password_confirm')
@never_cache
@require_http_methods(['GET', 'POST'])
def confirm_view(request: HttpRequest, uidb64: str, token: str) -> HttpResponse:
    """新しいパスワード入力・再設定確定画面。"""
    user = get_valid_user_for_token(uidb64, token)

    if request.method == 'POST':
        if user is None:
            try:
                handle_invalid_token_attempt(request)
            except TooManyResetAttemptsError as exc:
                return render(
                    request,
                    'passreset_app/confirm.html',
                    {'validlink': False, 'error_message': str(exc)},
                    status=429,
                )
            return render(
                request,
                'passreset_app/confirm.html',
                {'validlink': False},
                status=400,
            )

        form = PasswordResetConfirmForm(user=user, data=request.POST)
        if not form.is_valid():
            return render(
                request,
                'passreset_app/confirm.html',
                {'validlink': True, 'form': form},
                status=400,
            )

        try:
            reset_password_with_token(
                request,
                uidb64=uidb64,
                token=token,
                new_password=form.cleaned_data['new_password'],
            )
        except TooManyResetAttemptsError as exc:
            return render(
                request,
                'passreset_app/confirm.html',
                {'validlink': False, 'error_message': str(exc)},
                status=429,
            )
        except InvalidResetTokenError:
            return render(
                request,
                'passreset_app/confirm.html',
                {'validlink': False},
                status=400,
            )

        return HttpResponseRedirect(reverse('passreset_app:complete'), status=303)

    if user is None:
        return render(
            request,
            'passreset_app/confirm.html',
            {'validlink': False},
            status=400,
        )

    form = PasswordResetConfirmForm(user=user)
    return render(
        request,
        'passreset_app/confirm.html',
        {'validlink': True, 'form': form},
    )


@require_GET
def complete_view(request: HttpRequest) -> HttpResponse:
    """パスワード再設定完了画面。"""
    return render(request, 'passreset_app/complete.html')