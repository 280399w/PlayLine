from django.core.management.base import BaseCommand

from billing_app.models import Plan

PLANS = [("小規模大会", "tournament", 1000, 32), ("中規模大会", "tournament", 1500, 64),
         ("大規模大会", "tournament", 3000, None), ("ライト", "featured", 300, None),
         ("スタンダード", "featured", 600, None), ("プレミアム", "featured", 900, None),
         ("広告非表示", "monthly", 300, None)]


class Command(BaseCommand):
    help = "料金プランの初期データを登録する（何度実行しても重複しない）。"

    def handle(self, *args, **options):
        for name, plan_type, price, max_players in PLANS:
            Plan.objects.get_or_create(name=name, plan_type=plan_type,
                                       defaults={"price": price, "max_players": max_players})
