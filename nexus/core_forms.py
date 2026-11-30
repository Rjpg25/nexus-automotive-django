from django import forms
from django.utils import timezone

from .core_services import periodo_evaluacion
from .forms import BootstrapModelForm
from .models import CorteCore, ReglaEvaluacionCore


class EvaluacionCoreForm(forms.Form):
    corte = forms.DateField(label="Mes de corte", input_formats=["%Y-%m"],
        widget=forms.DateInput(format="%Y-%m", attrs={"type": "month", "class": "form-control"}))
    meses = forms.TypedChoiceField(label="Período a comparar", choices=CorteCore.MESES, coerce=int,
        widget=forms.Select(attrs={"class": "form-select"}))

    def clean_corte(self):
        corte = self.cleaned_data["corte"].replace(day=1)
        if corte >= timezone.localdate().replace(day=1):
            raise forms.ValidationError("Selecciona un mes que ya haya cerrado.")
        return corte

    def clean(self):
        datos = super().clean()
        if "corte" in datos and "meses" in datos:
            periodo_evaluacion(datos["corte"], datos["meses"])
        return datos


class ReglaEvaluacionCoreForm(BootstrapModelForm):
    class Meta:
        model = ReglaEvaluacionCore
        fields = ["nombre", "prioridad", "minimo_indice", "minimo_promedio", "minima_mejora", "beneficio", "cupo", "vigencia_dias", "activa"]
        help_texts = {
            "prioridad": "Se elige la primera regla cumplida, desde la prioridad mayor.",
            "minimo_promedio": "Promedio por mes: permite usar el mismo criterio en 3, 6 o 12 meses.",
            "minima_mejora": "Crecimiento frente al período anterior completo de igual duración.",
        }
