import io
import zipfile
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import Entry
from .seeds import load_bb

class LibraryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="ana", password="SenhaTeste123!")
        self.other = get_user_model().objects.create_user(username="bia", password="SenhaTeste123!")
        self.client.force_login(self.user)
        self.contest = Entry.objects.create(owner=self.user, kind="contest", title="Concurso")
        self.subject = Entry.objects.create(owner=self.user, parent=self.contest, kind="subject", title="Python")
        self.note = Entry.objects.create(owner=self.user, parent=self.subject, kind="note", title="Listas", body="# Listas\n\n**Exemplo**")
    def test_isolation(self):
        self.client.force_login(self.other)
        for suffix in ["", "editar/", "excluir/", "exportar/", "importar/"]:
            self.assertEqual(self.client.get(f"/item/{self.note.pk}/{suffix}").status_code, 404)
        self.assertEqual(self.client.post(f"/item/{self.note.pk}/editar/", {"title": "Roubo", "body": "X"}).status_code, 404)
        self.assertEqual(self.client.post(f"/item/{self.note.pk}/excluir/").status_code, 404)
        self.assertEqual(self.client.get(f"/novo/?parent={self.subject.pk}&kind=note").status_code, 404)
        self.assertNotContains(self.client.get("/?q=Listas"), "Listas</h3>")
    def test_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get("/").status_code, 302)
    def test_create_edit_review(self):
        response = self.client.post(f"/novo/?parent={self.subject.pk}&kind=note", {"title": "Tuplas", "body": "Imutáveis"})
        self.assertEqual(response.status_code, 302)
        item = Entry.objects.get(title="Tuplas")
        self.client.post(f"/item/{item.pk}/editar/", {"title": "Tuplas", "body": "Novo", "reviewed": "on"})
        item.refresh_from_db()
        self.assertEqual(item.body, "Novo")
        self.assertTrue(item.reviewed)
    def test_hierarchy(self):
        with self.assertRaises(ValidationError):
            Entry.objects.create(owner=self.user, parent=self.note, kind="folder", title="Inválido")
        with self.assertRaises(ValidationError):
            Entry.objects.create(owner=self.other, parent=self.subject, kind="note", title="Inválido")
    def test_markdown_sanitized(self):
        self.note.body = '<script>alert(1)</script><img src=x onerror=alert(2)>\n\n[ruim](javascript:alert)'
        self.note.save()
        response = self.client.get(f"/item/{self.note.pk}/")
        self.assertNotContains(response, "<script>")
        self.assertNotContains(response, "onerror=")
        self.assertNotContains(response, 'href="javascript:')
    def test_export_preserves_markdown(self):
        response = self.client.get(f"/item/{self.contest.pk}/exportar/")
        archive = zipfile.ZipFile(io.BytesIO(response.content))
        file = next(x for x in archive.namelist() if x.endswith(".md"))
        self.assertEqual(archive.read(file).decode(), self.note.body)
    def test_import(self):
        f = SimpleUploadedFile("Resumo.md", "# Olá".encode())
        response = self.client.post(f"/item/{self.subject.pk}/importar/", {"file": f})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Entry.objects.get(title="Resumo").body, "# Olá")
    def test_invalid_upload(self):
        f = SimpleUploadedFile("x.exe", b"x")
        response = self.client.post(f"/item/{self.subject.pk}/importar/", {"file": f})
        self.assertContains(response, "Envie um arquivo")
    def test_csrf_and_non_destructive_get(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(f"/item/{self.note.pk}/excluir/").status_code, 403)
        self.client.get(f"/item/{self.note.pk}/excluir/")
        self.assertTrue(Entry.objects.filter(pk=self.note.pk).exists())
        self.assertEqual(self.client.get("/modelo-bb/").status_code, 405)
    def test_seed_complete_idempotent_and_private(self):
        contest = load_bb(self.user)
        self.assertEqual(contest.children.count(), 7)
        counts = [s.children.count() for s in contest.children.order_by("pk")]
        self.assertEqual(counts, [9, 1, 11, 15, 10, 24, 6])
        count = Entry.objects.count()
        load_bb(self.user)
        self.assertEqual(Entry.objects.count(), count)
        self.assertFalse(Entry.objects.filter(owner=self.other).exists())

