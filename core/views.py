from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import Q
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .models import Task
from .forms import TaskForm


# -------- Helpers --------
def user_tasks_queryset(user):
    """QS base: tarefas onde o usuário é criador OU responsável."""
    return (
        Task.objects
        .filter(Q(criador=user) | Q(responsavel=user))
        .select_related("responsavel", "criador")
        .order_by("-atualizado_em")
        .distinct()
    )


# -------- Auth / Signup --------
def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("dashboard")
    else:
        form = UserCreationForm()
    return render(request, "signup.html", {"form": form})


# -------- Dashboard --------
@login_required
def dashboard(request):
    base_qs = user_tasks_queryset(request.user)

    status = request.GET.get("status")
    qs_view = base_qs
    if status in {"pendente", "andamento", "concluida"}:
        qs_view = qs_view.filter(status=status)

    contagens = {
        "pendente": base_qs.filter(status="pendente").count(),
        "andamento": base_qs.filter(status="andamento").count(),
        "concluida": base_qs.filter(status="concluida").count(),
        "total": base_qs.count(),
    }

    return render(
        request,
        "dashboard.html",
        {"contagens": contagens, "tarefas": qs_view[:10]},
    )


# -------- Permissão por objeto --------
class ApenasDonoOuResponsavel(UserPassesTestMixin):
    def test_func(self):
        obj = self.get_object()
        u = self.request.user
        return (obj.criador_id == u.id) or (obj.responsavel_id == u.id)


# -------- Listar / Criar / Editar / Excluir --------
class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "task_list.html"
    paginate_by = 10

    def get_queryset(self):
        u = self.request.user
        qs = user_tasks_queryset(u)
        busca = self.request.GET.get("q")
        if busca:
            qs = qs.filter(titulo__icontains=busca)
        filtro = self.request.GET.get("status")
        if filtro in {"pendente", "andamento", "concluida"}:
            qs = qs.filter(status=filtro)
        return qs


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "task_form.html"
    success_url = reverse_lazy("task_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.criador = self.request.user
        return super().form_valid(form)


class TaskUpdateView(LoginRequiredMixin, ApenasDonoOuResponsavel, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = "task_form.html"
    success_url = reverse_lazy("task_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class TaskDeleteView(LoginRequiredMixin, ApenasDonoOuResponsavel, DeleteView):
    model = Task
    template_name = "task_confirm_delete.html"
    success_url = reverse_lazy("task_list")


# -------- Mudança de status (links/botões) --------
@login_required
def mudar_status(request, pk, novo):
    task = get_object_or_404(Task, pk=pk)
    if task.criador != request.user and task.responsavel != request.user:
        return redirect("task_list")
    if novo in dict(Task.STATUS):
        task.status = novo
        task.save()
    return redirect("task_list")


# -------- Kanban (drag & drop) --------
@ensure_csrf_cookie
@login_required
def kanban(request):
    base_qs = user_tasks_queryset(request.user)
    ctx = {
        "pendente":  base_qs.filter(status="pendente"),
        "andamento": base_qs.filter(status="andamento"),
        "concluida": base_qs.filter(status="concluida"),
        "contagens": {
            "pendente":  base_qs.filter(status="pendente").count(),
            "andamento": base_qs.filter(status="andamento").count(),
            "concluida": base_qs.filter(status="concluida").count(),
            "total":     base_qs.count(),
        },
    }
    return render(request, "kanban.html", ctx)


@require_POST
@login_required
def mudar_status_api(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if task.criador != request.user and task.responsavel != request.user:
        return HttpResponseForbidden("Sem permissão.")

    novo = request.POST.get("novo")
    if novo not in dict(Task.STATUS):
        return JsonResponse({"ok": False, "error": "Status inválido"}, status=400)

    task.status = novo
    task.save()

    base_qs = user_tasks_queryset(request.user)
    data = {
        "ok": True,
        "id": task.id,
        "status": task.status,
        "counts": {
            "pendente":  base_qs.filter(status="pendente").count(),
            "andamento": base_qs.filter(status="andamento").count(),
            "concluida": base_qs.filter(status="concluida").count(),
            "total":     base_qs.count(),
        }
    }
    return JsonResponse(data, status=200)
