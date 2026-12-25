from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.shortcuts import redirect, render
from django.utils import timezone

from tournament_app.models import Tournament

from .models import ContractQuote, Plan, TournamentContract, UserSubscription
from .services import apply_quote, create_quote, mock_pay


@login_required
def billing_view(request):
    mock = getattr(settings, "BILLING_MOCK_ENABLED", False)
    if request.method == "POST":
        data = request.POST
        if data.get("action") == "cancel":
            UserSubscription.objects.filter(user=request.user, status="active").update(
                cancel_at_period_end=True)
            messages.success(request, "解約を受け付けました。期限までは利用できます。")
            return redirect(f"{request.path}?tab=monthly")
        try:
            if data.get("action") == "quote":
                quote = create_quote(user=request.user, plan_ids=data.getlist("plan"),
                                     tournament_id=data.get("tournament") or None)
                return redirect(f"{request.path}?quote={quote.pk}")
            if data.get("action") == "apply":
                apply_quote(user=request.user, quote_id=data.get("quote"))
                messages.success(request, "申し込みました。")
            elif data.get("action") == "pay" and mock:
                mock_pay(user=request.user, key=data.get("key"))
                messages.success(request, "模擬決済が完了しました。")
        except (ValidationError, ObjectDoesNotExist, ValueError) as exc:
            messages.error(request, getattr(exc, "messages", ["対象が正しくありません。"])[0])
        return redirect("billing_app:index")
    try:
        quote = ContractQuote.objects.filter(pk=request.GET.get("quote") or None,
                                             user=request.user, consumed_at=None).first()
    except ValidationError:
        quote = None
    contracts = [*UserSubscription.objects.filter(user=request.user).select_related("plan"),
                 *TournamentContract.objects.filter(applied_by=request.user)
                 .select_related("plan", "tournament")]
    return render(request, "billing_app/index.html", {
        "plans": Plan.objects.filter(is_active=True).order_by("plan_type", "price"),
        "tournaments": Tournament.objects.filter(organizer=request.user, status="scheduled",
                                                 event_date__gt=timezone.now()).order_by("event_date"),
        "tab": request.GET.get("tab", "tournament"),
        "sub": UserSubscription.objects.filter(user=request.user, status="active",
                                               expires_at__gt=timezone.now()).first(),
        "quote": quote, "contracts": contracts, "mock": mock})
