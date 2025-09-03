from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from django.http import HttpResponse
from django.db.models import Q
import csv
from .models import Task

admin.site.site_header  = "Tarefas Web — Admin"
admin.site.site_title   = "Tarefas Web"
admin.site.index_title  = "Painel de Controle"


class PrazoFilter(admin.SimpleListFilter):
    title = "prazo (status)"
    parameter_name = "prazo_status"

    def lookups(self, request, model_admin):
        return [
            ("sem_prazo", "Sem prazo"),
            ("vencidas", "Vencidas"),
            ("hoje", "Vence hoje"),
            ("48h", "Nas próximas 48h"),
            ("7d", "Nos próximos 7 dias"),
            ("futuras", "Futuras (> 7 dias)"),
        ]

    def queryset(self, request, queryset):
        hoje = timezone.localdate()
        if self.value() == "sem_prazo":
            return queryset.filter(prazo__isnull=True)
        if self.value() == "vencidas":
            return queryset.filter(prazo__lt=hoje)
        if self.value() == "hoje":
            return queryset.filter(prazo=hoje)
        if self.value() == "48h":
            return queryset.filter(prazo__gte=hoje, prazo__lte=hoje + timezone.timedelta(days=2))
        if self.value() == "7d":
            return queryset.filter(prazo__gte=hoje, prazo__lte=hoje + timezone.timedelta(days=7))
        if self.value() == "futuras":
            return queryset.filter(prazo__gt=hoje + timezone.timedelta(days=7))
        return queryset


@admin.action(description="Marcar como Em andamento")
def marcar_andamento(modeladmin, request, queryset):
    updated = queryset.update(status="andamento")
    modeladmin.message_user(request, f"{updated} tarefa(s) atualizadas para 'Em andamento'.")

@admin.action(description="Marcar como Concluída")
def marcar_concluida(modeladmin, request, queryset):
    updated = queryset.update(status="concluida")
    modeladmin.message_user(request, f"{updated} tarefa(s) marcadas como 'Concluída'.")

@admin.action(description="Atribuir selecionadas a mim")
def atribuir_a_mim(modeladmin, request, queryset):
    updated = queryset.update(responsavel=request.user)
    modeladmin.message_user(request, f"{updated} tarefa(s) atribuídas a {request.user.username}.")

@admin.action(description="Limpar responsável")
def limpar_responsavel(modeladmin, request, queryset):
    updated = queryset.update(responsavel=None)
    modeladmin.message_user(request, f"Responsável removido em {updated} tarefa(s).")

@admin.action(description="Duplicar tarefas selecionadas")
def duplicar_tarefas(modeladmin, request, queryset):
    copias = []
    for t in queryset:
        t.pk = None
        t.titulo = f"{t.titulo} (cópia)"
        t.criador = request.user
        copias.append(t)
    Task.objects.bulk_create(copias)
    modeladmin.message_user(request, f"{len(copias)} cópia(s) criada(s).")

@admin.action(description="Exportar CSV (tarefas selecionadas)")
def exportar_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=tarefas.csv"
    writer = csv.writer(response)
    writer.writerow(["id","titulo","status","responsavel","criador","prazo","atualizado_em"])
    for t in queryset.select_related("responsavel","criador"):
        writer.writerow([
            t.id,
            t.titulo,
            t.status,
            getattr(t.responsavel, "username", ""),
            getattr(t.criador, "username", ""),
            t.prazo.isoformat() if t.prazo else "",
            t.atualizado_em.strftime("%Y-%m-%d %H:%M"),
        ])
    return response


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    # Colunas
    list_display = (
        "id",
        "titulo",
        "status",
        "responsavel",
        "criador",
        "prazo",
        "dias_restantes",  
        "atualizado_em",
    )
    list_display_links = ("titulo",)
    list_select_related = ("responsavel", "criador")

    # Filtros e busca
    list_filter = ("status", "responsavel", "criador", PrazoFilter, "prazo")
    search_fields = ("titulo", "descricao", "responsavel__username", "criador__username")
    ordering = ("-atualizado_em",)
    date_hierarchy = "atualizado_em"

    list_editable = ("status", "prazo", "responsavel")
    actions_on_top = True
    actions_on_bottom = True
    list_per_page = 25
    empty_value_display = "—"

    autocomplete_fields = ("responsavel", "criador")

    readonly_fields = ("criado_em", "atualizado_em")

    fieldsets = (
        (None, {"fields": ("titulo", "descricao", "status")}),
        ("Atribuição", {"fields": ("criador", "responsavel")}),
        ("Prazo & Auditoria", {"fields": ("prazo", "criado_em", "atualizado_em")}),
    )

    # Ações
    actions = [
        marcar_andamento,
        marcar_concluida,
        atribuir_a_mim,
        limpar_responsavel,
        duplicar_tarefas,
        exportar_csv,
    ]

    def get_readonly_fields(self, request, obj=None):
        ro = list(self.readonly_fields)
        if obj and not request.user.is_superuser:
            ro.append("criador")
        return ro

    @admin.display(description="Prazo em")
    def dias_restantes(self, obj):
        if not obj.prazo:
            return "—"
        hoje = timezone.localdate()
        delta = (obj.prazo - hoje).days
        if delta < 0:
            return format_html('<span style="color:#dc3545;">Atrasada {}d</span>', abs(delta))
        if delta == 0:
            return format_html('<span style="color:#ffc107;">Hoje</span>')
        if delta <= 7:
            return format_html('<span style="color:#0d6efd;">Em {}d</span>', delta)
        return format_html('<span style="color:#198754;">Em {}d</span>', delta)

    def save_model(self, request, obj, form, change):
        if not change and not obj.criador_id:
            obj.criador = request.user
        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("responsavel", "criador")
