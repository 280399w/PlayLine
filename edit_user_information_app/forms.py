from django import forms


class ProfileForm(forms.Form):
    player_name = forms.CharField(label="プレイヤー名", max_length=50)
    profile = forms.CharField(label="自己紹介（公開されます）", max_length=2000, required=False,
                              widget=forms.Textarea)
    avatar_color = forms.ChoiceField(label="アバターの色", widget=forms.RadioSelect, required=False,
        choices=[("blue", "青"), ("green", "緑"), ("orange", "オレンジ"), ("purple", "紫")])
