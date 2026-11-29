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

    def test_navigation_lists_only_owned_contests_on_every_page(self):
        Entry.objects.create(owner=self.other, kind="contest", title="Concurso secreto")
        for path in ["/", "/perfil/", f"/item/{self.note.pk}/", "/contas/password_change/"]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, f'href="/item/{self.contest.pk}/"')
                self.assertNotContains(response, "Concurso secreto")
                self.assertContains(response, "<summary>Minha biblioteca</summary>")
                self.assertContains(response, "+ Novo concurso")
                self.assertContains(response, 'type="submit">Sair</button>')
                self.assertNotContains(response, "Sair ·")

    def test_anonymous_navigation_and_profile(self):
        self.client.logout()
        self.assertRedirects(self.client.get("/perfil/"), "/contas/login/?next=/perfil/")
        response = self.client.get("/contas/login/")
        self.assertNotContains(response, f'href="/item/{self.contest.pk}/"')
        self.assertNotContains(response, "<summary>Minha biblioteca</summary>")

    def test_profile_changes_password_and_keeps_session(self):
        response = self.client.post("/perfil/", {
            "old_password": "SenhaTeste123!", "new_password1": "NovaSenha987!",
            "new_password2": "NovaSenha987!",
        }, follow=True)
        self.assertContains(response, "Senha alterada com sucesso.")
        self.user.refresh_from_db()
        self.other.refresh_from_db()
        self.assertTrue(self.user.check_password("NovaSenha987!"))
        self.assertTrue(self.other.check_password("SenhaTeste123!"))
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_profile_rejects_invalid_passwords(self):
        for old, new, confirm in [
            ("incorreta", "NovaSenha987!", "NovaSenha987!"),
            ("SenhaTeste123!", "NovaSenha987!", "Diferente123!"),
            ("SenhaTeste123!", "123", "123"),
        ]:
            with self.subTest(old=old, new=new):
                response = self.client.post("/perfil/", {
                    "old_password": old, "new_password1": new, "new_password2": confirm,
                })
                self.assertTrue(response.context["form"].errors)
                self.user.refresh_from_db()
                self.assertTrue(self.user.check_password("SenhaTeste123!"))

    def test_profile_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post("/perfil/", {
            "old_password": "SenhaTeste123!", "new_password1": "NovaSenha987!",
            "new_password2": "NovaSenha987!",
        }).status_code, 403)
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

