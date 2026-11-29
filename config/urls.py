from django.urls import path, include
from notebooks import views
urlpatterns = [
    path("contas/", include("django.contrib.auth.urls")),
    path("cadastro/", views.signup, name="signup"),
    path("perfil/", views.profile, name="profile"),
    path("", views.library, name="library"),
    path("item/<int:pk>/", views.detail, name="detail"),
    path("novo/", views.create, name="create"),
    path("item/<int:pk>/editar/", views.edit, name="edit"),
    path("item/<int:pk>/excluir/", views.delete, name="delete"),
    path("item/<int:pk>/exportar/", views.export, name="export"),
    path("item/<int:pk>/importar/", views.import_md, name="import"),
    path("modelo-bb/", views.seed_bb, name="seed"),
]

