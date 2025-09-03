# core/forms.py
from django import forms
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Task

class DateInput(forms.DateInput):
    input_type = "date"

class TaskForm(forms.ModelForm):
    responsavel = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True).order_by("username"),
        required=False,
        label="Responsável",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    class Meta:
        model = Task
        fields = ["titulo", "descricao", "status", "responsavel", "prazo"]
        labels = {
            "titulo": "Título",
            "descricao": "Descrição",
            "status": "Status",
            "prazo": "Prazo",
        }
        help_texts = {
            "descricao": "Detalhes, links e observações da tarefa.",
            "prazo": "Opcional. Use para organizar seu cronograma.",
        }
        widgets = {
            "titulo": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ex.: Implementar login"
            }),
            "descricao": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Explique o que precisa ser feito…"
            }),
            "status": forms.Select(attrs={"class": "form-select"}),
            "prazo": DateInput(attrs={"class": "form-control"}),
        }
        error_messages = {
            "titulo": {
                "required": "Informe um título.",
            },
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.fields["titulo"].strip = True

    def clean_titulo(self):
        titulo = (self.cleaned_data.get("titulo") or "").strip()
        if len(titulo) < 3:
            raise forms.ValidationError("O título precisa ter pelo menos 3 caracteres.")
        return titulo

    def clean_prazo(self):
        prazo = self.cleaned_data.get("prazo")
        if prazo and prazo < timezone.localdate():
            raise forms.ValidationError("O prazo não pode ser no passado.")
        return prazo
