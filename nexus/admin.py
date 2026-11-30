from django.contrib import admin
from .forms import EmpresaForm, ReglaBeneficioForm
from .models import Correccion, CorteCore, Empresa, ReglaBeneficio, ReglaEvaluacionCore, ResultadoCorteCore, Trabajo

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    form = EmpresaForm
    list_display = ["nombre", "activa"]
    list_filter = ["activa"]
    search_fields = ["nombre"]

@admin.register(ReglaBeneficio)
class ReglaAdmin(admin.ModelAdmin):
    form = ReglaBeneficioForm
    list_display = ["nombre", "minimo_lavados", "cupo", "vigencia_dias", "activa"]
    list_filter = ["activa"]

class SoloLecturaAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(Trabajo)
class TrabajoAdmin(SoloLecturaAdmin):
    exclude = ["firma"]
    list_display = ["patente", "empresa", "fecha_servicio", "estado"]
    list_filter = ["estado", "empresa"]
    search_fields = ["patente"]

@admin.register(Correccion)
class CorreccionAdmin(SoloLecturaAdmin):
    list_display = ["trabajo", "autor", "motivo", "fecha"]


@admin.register(ReglaEvaluacionCore)
class ReglaEvaluacionAdmin(admin.ModelAdmin):
    from .core_forms import ReglaEvaluacionCoreForm
    form = ReglaEvaluacionCoreForm
    list_display = ["nombre", "prioridad", "minimo_indice", "minimo_promedio", "minima_mejora", "cupo", "activa"]
    list_filter = ["activa"]


@admin.register(CorteCore)
class CorteCoreAdmin(SoloLecturaAdmin):
    list_display = ["corte", "meses", "total_actual", "total_anterior", "creado_por", "creado_en"]
    list_filter = ["meses"]


@admin.register(ResultadoCorteCore)
class ResultadoCorteAdmin(SoloLecturaAdmin):
    list_display = ["empresa_nombre", "corte", "total_actual", "mejora", "indice", "nivel"]
