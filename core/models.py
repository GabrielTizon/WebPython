from django.db import models
from django.contrib.auth.models import User

class Task(models.Model):
    STATUS = [
        ("pendente", "Pendente"),
        ("andamento", "Em andamento"),
        ("concluida", "Concluída"),
    ]
    titulo = models.CharField(max_length=120)
    descricao = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="pendente")
    criador = models.ForeignKey(User, on_delete=models.CASCADE, related_name="criadas")
    responsavel = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="atribuídas")
    prazo = models.DateField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-atualizado_em"]

    def __str__(self):
        return self.titulo
