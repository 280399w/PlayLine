from django import forms


class TournamentSearchForm(forms.Form):
    """大会検索フォーム（M-07）。"""

    STATUS_CHOICES = [
        ("", "すべて"),
        ("scheduled", "開催予定"),
        ("running", "開催中"),
        ("finished", "終了済み"),
        ("canceled", "中止"),
    ]

    title = forms.CharField(
        label="大会名",
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "キーワードを入力"}),
    )
    game_title = forms.CharField(
        label="対象ゲーム",
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "例: VALORANT"}),
    )
    event_date = forms.DateField(
        label="開催日",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    status = forms.ChoiceField(
        label="開催状況",
        choices=STATUS_CHOICES,
        required=False,
    )
    page = forms.IntegerField(
        min_value=1,
        required=False,
        initial=1,
    )

    def clean_page(self) -> int:
        return self.cleaned_data.get("page") or 1

class TournamentForm(forms.ModelForm):
    """大会作成フォーム（M-06）。"""
    class Meta:
        from .models import Tournament as model
        fields = ["title", "game_title", "venue", "format_type", "max_participants",
                  "event_date", "event_end_date", "entry_start_date", "entry_end_date",
                  "checkin_start_at", "checkin_end_at", "entry_conditions", "rules", "is_public"]
        labels = dict(zip(fields, ["大会名", "対象ゲーム", "会場・URL", "形式", "定員", "開始日時",
                  "終了予定", "受付開始", "受付終了", "当日受付開始", "当日受付終了", "参加条件",
                  "ルール", "公開する"]))
        widgets = {f: forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M") for f in fields
                   if f.endswith(("date", "_at"))}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rules"].required = False

    def clean(self):
        data = super().clean()
        for start, end in [("event_date", "event_end_date"),
                           ("entry_start_date", "entry_end_date"),
                           ("checkin_start_at", "checkin_end_at")]:
            if data.get(start) and data.get(end) and data[start] >= data[end]:
                self.add_error(end, "開始より後の日時を指定してください。")
        return data
