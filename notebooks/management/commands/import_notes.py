import json
from pathlib import Path
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from notebooks.models import Entry
from notebooks.seeds import load_bb
class Command(BaseCommand):
    help = "Importa resumos autorais de um JSON local sem sobrescrever existentes."
    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--file", required=True)
    @transaction.atomic
    def handle(self, *args, **options):
        user = get_user_model().objects.get(username=options["username"])
        rows = json.loads(Path(options["file"]).read_text())
        contest = load_bb(user)
        for row in rows:
            subject = contest.children.get(title=row["subject"], kind="subject")
            folder = subject.children.filter(title__startswith=row["topic"] + " —").first()
            if not folder:
                raise CommandError("Assunto não encontrado: " + row["topic"])
            Entry.objects.get_or_create(owner=user, parent=folder, kind="note", title=row["title"], defaults={"body": row["body"]})
        self.stdout.write(self.style.SUCCESS("Resumos importados."))

