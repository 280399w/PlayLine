from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import get_token
from django.urls import reverse


@login_required
def home_view(request: HttpRequest) -> HttpResponse:
    token = get_token(request)
    logout_url = reverse('login_app:logout')
    return HttpResponse(
        f'<p>ログイン中: {request.user.email}</p>'
        f'<form method="post" action="{logout_url}">'
        f'<input type="hidden" name="csrfmiddlewaretoken" value="{token}">'
        f'<button type="submit">ログアウト</button>'
        f'</form>'
    )