from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from core import views as core_views

urlpatterns = [
    path("admin/", admin.site.urls),

    # Auth
    path("login/",  auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="login"), name="logout"),
    path("signup/", core_views.signup, name="signup"),

    # App
    path("", core_views.dashboard, name="dashboard"),
    path("tarefas/", core_views.TaskListView.as_view(), name="task_list"),
    path("tarefas/nova/", core_views.TaskCreateView.as_view(), name="task_create"),
    path("tarefas/<int:pk>/editar/", core_views.TaskUpdateView.as_view(), name="task_update"),
    path("tarefas/<int:pk>/excluir/", core_views.TaskDeleteView.as_view(), name="task_delete"),
    path("tarefas/<int:pk>/status/<str:novo>/", core_views.mudar_status, name="task_status"),

    # Kanban
    path("kanban/", core_views.kanban, name="kanban"),
    path("api/tarefas/<int:pk>/status/", core_views.mudar_status_api, name="task_status_api"),
]
