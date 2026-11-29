from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Entry(models.Model):
    class Kind(models.TextChoices):
        CONTEST = "contest", "Concurso"
        SUBJECT = "subject", "Disciplina"
        FOLDER = "folder", "Pasta"
        NOTE = "note", "Resumo"
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    title = models.CharField(max_length=180)
    body = models.TextField(blank=True)
    reviewed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["kind", "title"]
    def clean(self):
        allowed = {None: {"contest"}, "contest": {"subject"}, "subject": {"folder", "note"}, "folder": {"folder", "note"}, "note": set()}
        parent_kind = self.parent.kind if self.parent_id else None
        if self.kind not in allowed[parent_kind]:
            raise ValidationError("Hierarquia inválida: concurso → disciplina → pasta/resumo.")
        if self.parent_id and self.parent.owner_id != self.owner_id:
            raise ValidationError("O item deve pertencer ao mesmo usuário.")
        if self.pk and self.parent_id == self.pk:
            raise ValidationError("Uma pasta não pode conter a si mesma.")
    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)
    def __str__(self):
        return self.title
    def ancestors(self):
        result, item = [], self.parent
        while item:
            result.append(item)
            item = item.parent
        return list(reversed(result))

