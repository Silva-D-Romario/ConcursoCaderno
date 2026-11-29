from django import forms
from .models import Entry
class EntryForm(forms.ModelForm):
    class Meta:
        model = Entry
        fields = ["title", "body", "reviewed"]
        labels = {"title": "Título", "body": "Conteúdo Markdown", "reviewed": "Já revisei este resumo"}
        widgets = {"body": forms.Textarea(attrs={"rows": 20, "spellcheck": "true"})}
class ImportForm(forms.Form):
    file = forms.FileField(label="Arquivo Markdown (.md, até 1 MB)")
    def clean_file(self):
        f = self.cleaned_data["file"]
        if not f.name.lower().endswith(".md") or f.size > 1024 * 1024:
            raise forms.ValidationError("Envie um arquivo .md de até 1 MB.")
        try:
            f.markdown = f.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            raise forms.ValidationError("O arquivo deve usar UTF-8.")
        return f

