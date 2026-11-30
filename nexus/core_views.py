from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .core_forms import EvaluacionCoreForm, ReglaEvaluacionCoreForm
from .core_services import datos_grafico, evaluar_empresas, guardar_corte, leer_corte
from .models import CorteCore, ReglaEvaluacionCore
from .permissions import acceso
from .views import guardar_catalogo


def _contexto(form, resultado=None, registro=None, existente=None):
    return {"seccion": "core_evaluacion", "form": form, "resultado": resultado,
            "registro": registro, "existente": existente, "grafico": datos_grafico(resultado) if resultado else None}


@acceso(admin=True)
@require_GET
def evaluar(request):
    corte = (timezone.localdate().replace(day=1) - timedelta(days=1)).replace(day=1)
    valores = request.GET if request.GET else {"corte": corte.strftime("%Y-%m"), "meses": "3"}
    form = EvaluacionCoreForm(valores)
    resultado, existente = None, None
    if form.is_valid():
        resultado = evaluar_empresas(form.cleaned_data["corte"], form.cleaned_data["meses"])
        existente = CorteCore.objects.filter(corte=form.cleaned_data["corte"], meses=form.cleaned_data["meses"]).first()
    return render(request, "nexus/core_evaluacion.html", _contexto(form, resultado, existente=existente))


@acceso(admin=True)
@require_POST
def corte_guardar(request):
    form = EvaluacionCoreForm(request.POST)
    if form.is_valid():
        try:
            registro = guardar_corte(form.cleaned_data["corte"], form.cleaned_data["meses"], request.user)
        except (ValidationError, IntegrityError):
            existente = CorteCore.objects.filter(corte=form.cleaned_data["corte"], meses=form.cleaned_data["meses"]).first()
            if existente:
                messages.info(request, "Este período ya tiene un corte guardado. Se muestra su resultado histórico.")
                return redirect("nexus:core_corte_detalle", pk=existente.pk)
            form.add_error(None, "No se pudo guardar el corte. Revisa los datos y vuelve a comparar.")
        else:
            messages.success(request, "Corte guardado con sus resultados y criterios de beneficio.")
            return redirect("nexus:core_corte_detalle", pk=registro.pk)
    return render(request, "nexus/core_evaluacion.html", _contexto(form), status=400)


@acceso(admin=True)
@require_GET
def cortes(request):
    queryset = CorteCore.objects.select_related("creado_por").order_by("-corte", "-pk")
    return render(request, "nexus/core_cortes.html", {"seccion": "core_evaluacion",
        "pagina": Paginator(queryset, 12).get_page(request.GET.get("page"))})


@acceso(admin=True)
@require_GET
def corte_detalle(request, pk):
    registro = get_object_or_404(CorteCore.objects.select_related("creado_por"), pk=pk)
    form = EvaluacionCoreForm(initial={"corte": registro.corte, "meses": registro.meses})
    return render(request, "nexus/core_evaluacion.html", _contexto(form, leer_corte(registro), registro))


@acceso(admin=True)
@require_GET
def reglas(request):
    return render(request, "nexus/core_reglas.html", {"seccion": "core_evaluacion", "reglas": ReglaEvaluacionCore.objects.all()})


@acceso(admin=True)
@require_http_methods(["GET", "POST"])
def regla_form(request, pk=None):
    objeto = get_object_or_404(ReglaEvaluacionCore, pk=pk) if pk else None
    form = ReglaEvaluacionCoreForm(request.POST if request.method == "POST" else None, instance=objeto)
    return guardar_catalogo(request, form, "Editar beneficio por desempeño" if pk else "Nuevo beneficio por desempeño", "nexus:core_reglas", "core_evaluacion")


@acceso(admin=True)
@require_http_methods(["GET", "POST"])
def regla_eliminar(request, pk):
    objeto = get_object_or_404(ReglaEvaluacionCore, pk=pk)
    if request.method == "POST":
        objeto.delete()
        messages.success(request, "Regla eliminada. Los cortes guardados conservan sus criterios originales.")
        return redirect("nexus:core_reglas")
    return render(request, "nexus/confirmar.html", {"objeto": objeto, "retorno": "nexus:core_reglas",
        "seccion": "core_evaluacion", "aviso": "Se usará la configuración restante en nuevas evaluaciones; los cortes guardados se conservan."})
