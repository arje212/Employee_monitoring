from django import forms
from .models import AdminProfile
from django.contrib.auth.models import User


class AdminProfileForm(forms.ModelForm):
    username = forms.CharField(max_length=150)

    class Meta:
        model = AdminProfile
        fields = ['id_number', 'photo']

    def __init__(self, *args, **kwargs):
        self.user_instance = kwargs.pop('user_instance', None)
        super().__init__(*args, **kwargs)
        if self.user_instance:
            self.fields['username'].initial = self.user_instance.username

    def clean_username(self):
        username = self.cleaned_data['username']
        qs = User.objects.filter(username=username)
        if self.user_instance:
            qs = qs.exclude(pk=self.user_instance.pk)
        if qs.exists():
            raise forms.ValidationError("Username already taken.")
        return username
