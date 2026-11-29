import io
import zipfile
from pathlib import Path
import bleach
import markdown
from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from .forms import EntryForm, ImportForm
from .models import Entry
from .seeds import load_bb

def owned(request, pk):
    return get_object_or_404(Entry, pk=pk, owner=request.user)


@login_required
def profile(request):
    form = PasswordChangeForm(request.user, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Senha alterada com sucesso.")
        return redirect("profile")
    return render(request, "profile.html", {"form": form})


def signup(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("library")
    return render(request, "form.html", {"form": form, "title": "Crie seu caderno", "submit": "Criar conta"})
@login_required
def library(request):
    q = request.GET.get("q", "").strip()
    entries = Entry.objects.filter(owner=request.user)
    notes = entries.filter(kind="note")
    results = entries.filter(Q(title__icontains=q) | Q(body__icontains=q)) if q else entries.filter(parent=None)
    return render(request, "library.html", {"entries": results, "q": q, "total": notes.count(), "reviewed": notes.filter(reviewed=True).count()})
@login_required
def detail(request, pk):
    item = owned(request, pk)
    tags = set(bleach.sanitizer.ALLOWED_TAGS) | {"p", "pre", "h1", "h2", "h3", "h4", "hr", "br", "table", "thead", "tbody", "tr", "th", "td"}
    html = bleach.clean(markdown.markdown(item.body, extensions=["fenced_code", "tables"]), tags=tags, attributes={"a": ["href", "title"]}, protocols=["https", "http", "mailto"], strip=True)
    return render(request, "detail.html", {"item": item, "html": html, "children": item.children.filter(owner=request.user), "ancestors": item.ancestors()})
@login_required
def create(request):
    parent_id = request.GET.get("parent")
    parent = owned(request, parent_id) if parent_id else None
    kind = request.GET.get("kind", "contest")
    instance = Entry(owner=request.user, parent=parent, kind=kind)
    form = EntryForm(request.POST or None, instance=instance)
    if kind != "note":
        form.fields.pop("reviewed")
    if request.method == "POST" and form.is_valid():
        return redirect("detail", pk=form.save().pk)
    return render(request, "form.html", {"form": form, "title": "Novo item", "submit": "Criar"})
@login_required
def edit(request, pk):
    item = owned(request, pk)
    form = EntryForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        return redirect("detail", pk=form.save().pk)
    return render(request, "form.html", {"form": form, "title": "Editar " + item.title, "submit": "Salvar"})
@login_required
def delete(request, pk):
    item = owned(request, pk)
    parent = item.parent_id
    if request.method == "POST":
        item.delete()
        return redirect("detail", pk=parent) if parent else redirect("library")
    return render(request, "delete.html", {"item": item})
@login_required
def import_md(request, pk):
    parent = owned(request, pk)
    if parent.kind not in ("subject", "folder"):
        return HttpResponseBadRequest("Importe dentro de uma disciplina ou pasta.")
    form = ImportForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        f = form.cleaned_data["file"]
        item = Entry.objects.create(owner=request.user, parent=parent, kind="note", title=Path(f.name).stem[:180], body=f.markdown)
        return redirect("detail", pk=item.pk)
    return render(request, "form.html", {"form": form, "title": "Importar Markdown", "submit": "Importar"})
@login_required
def export(request, pk):
    item = owned(request, pk)
    if item.kind == "note":
        response = HttpResponse(item.body, content_type="text/markdown; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{slugify(item.title) or "resumo"}.md"'
        return response
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        def walk(node, prefix):
            path = prefix + f"{slugify(node.title) or 'item'}-{node.pk}"
            if node.kind == "note":
                archive.writestr(path + ".md", node.body)
            else:
                archive.writestr(path + "/", "")
                if node.body:
                    archive.writestr(path + "/README.md", node.body)
                for child in node.children.filter(owner=request.user):
                    walk(child, path + "/")
        walk(item, "")
    response = HttpResponse(buffer.getvalue(), content_type="application/zip")
    response["Content-Disposition"] = 'attachment; filename="caderno.zip"'
    return response
@login_required
@require_POST
def seed_bb(request):
    load_bb(request.user)
    messages.success(request, "Estrutura do edital adicionada. Os resumos são cadastrados separadamente.")
    return redirect("library")

