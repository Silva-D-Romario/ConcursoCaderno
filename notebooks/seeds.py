import re
from pathlib import Path
from django.db import transaction
from .models import Entry
SUBJECTS = ["LÍNGUA PORTUGUESA", "LÍNGUA INGLESA", "MATEMÁTICA", "ATUALIDADES DO MERCADO FINANCEIRO", "PROBABILIDADE E ESTATÍSTICA", "CONHECIMENTOS BANCÁRIOS", "TECNOLOGIA DA INFORMAÇÃO"]

@transaction.atomic
def load_bb(user):
    contest, _ = Entry.objects.get_or_create(owner=user, parent=None, kind="contest", title="Banco do Brasil 2022 — Agente de Tecnologia", defaults={"body": "Base: trecho do programa enviado por Romário. Referência histórica: seleção 2022/001. Não representa um edital novo.\n\nTecnologia da Informação reúne Banco de Dados e Desenvolvimento; são subpastas, não disciplinas oficiais separadas. Redação pode ser adicionada como disciplina de apoio.\n\nResumos e questões autorais devem ser revisados em conjunto com materiais de referência."})
    raw = (Path(__file__).resolve().parent / "data" / "bb2022.txt").read_text()
    for i, name in enumerate(SUBJECTS):
        text = raw.split(name + ":", 1)[1]
        if i + 1 < len(SUBJECTS):
            text = text.split(SUBJECTS[i + 1] + ":", 1)[0]
        text = text.split("ESCRITURÁRIO", 1)[0].strip()
        text = re.sub(r"\s+", " ", text)
        subject, _ = Entry.objects.get_or_create(owner=user, parent=contest, kind="subject", title=name.title(), defaults={"body": "## Programa fornecido\n\n" + text})
        markers = []
        for match in re.finditer(r"(?<!\d)(\d{1,2})\s*(?:-\s*|\.\s+)", text):
            if int(match.group(1)) == len(markers) + 1:
                markers.append(match)
        for n, match in enumerate(markers):
            number = match.group(1)
            end = markers[n + 1].start() if n + 1 < len(markers) else len(text)
            topic = text[match.end():end].strip()
            title = f"{int(number):02d} — {topic.split(';')[0].rstrip('.')}"[:180]
            Entry.objects.get_or_create(owner=user, parent=subject, kind="folder", title=title, defaults={"body": "## Conteúdo previsto\n\n" + topic + "\n\n**Resumo ainda não elaborado.**"})
    return contest

