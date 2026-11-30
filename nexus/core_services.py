"""Evaluación de uso, crecimiento y constancia. Propuesta académica Nexus v1."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import CorteCore, Empresa, ReglaEvaluacionCore, ResultadoCorteCore, Trabajo
from .permissions import es_administradora
from .services import desplazar_mes

D = Decimal
CIEN = D(100)
PARAMETROS = {
    "version": "nexus-v1",
    "peso_volumen": 40,
    "peso_mejora": 40,
    "peso_constancia": 20,
    "tope_mejora_puntaje": 100,
    "redondeo": "2 decimales, mitad hacia arriba, antes de elegir beneficio",
}


def redondear(value):
    return value.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def periodo_evaluacion(corte, meses):
    if type(corte) is not date or corte.day != 1:
        raise ValidationError("El corte debe ser el primer día de un mes.")
    if type(meses) is not int or meses not in (3, 6, 12):
        raise ValidationError("Selecciona 3, 6 o 12 meses.")
    if corte >= timezone.localdate().replace(day=1):
        raise ValidationError("Selecciona un mes que ya haya cerrado.")
    # Hace falta un período anterior completo dentro del calendario de date.
    if corte.year * 12 + corte.month - 1 < 12 + 2 * meses - 1:
        raise ValidationError("El corte es demasiado antiguo para comparar ambos períodos.")
    actual = [desplazar_mes(corte, n) for n in range(1 - meses, 1)]
    base = [desplazar_mes(actual[0], n) for n in range(-meses, 0)]
    return {"corte": corte, "meses": meses, "meses_actual": actual, "meses_base": base,
            "inicio": actual[0], "fin": desplazar_mes(corte, 1) - timedelta(days=1),
            "inicio_base": base[0], "fin_base": actual[0] - timedelta(days=1)}


def calcular_metricas(actual, anterior, maximo, total_general):
    """Función pura: períodos iguales, meses sin entregas representados por cero."""
    if not actual or len(actual) != len(anterior) or any(type(v) is not int or v < 0 for v in actual + anterior):
        raise ValidationError("Los períodos deben tener igual cantidad de meses y valores no negativos.")
    total, base = sum(actual), sum(anterior)
    if maximo < total or total_general < total:
        raise ValidationError("El máximo y el total de referencia no son válidos.")
    promedio = D(total) / len(actual)
    varianza = sum((D(v) - promedio) ** 2 for v in actual) / len(actual)
    desviacion = varianza.sqrt()
    mejora = redondear(D(total - base) * CIEN / base) if base else None
    volumen = redondear(D(total) * CIEN / maximo) if maximo else D(0)
    crecimiento = max(D(0), min(CIEN, mejora)) if mejora is not None else D(0)
    constancia = redondear(CIEN / (1 + desviacion / promedio)) if promedio else D(0)
    indice = redondear((volumen * PARAMETROS["peso_volumen"] + crecimiento * PARAMETROS["peso_mejora"] + constancia * PARAMETROS["peso_constancia"]) / CIEN)
    return {"mensual_actual": actual, "mensual_anterior": anterior, "total_actual": total,
            "total_anterior": base, "mejora": mejora, "promedio": redondear(promedio),
            "desviacion": redondear(desviacion), "constancia": constancia,
            "puntaje_volumen": volumen, "puntaje_mejora": crecimiento, "indice": indice,
            "participacion": redondear(D(total) * CIEN / total_general) if total_general else D(0)}


def _snapshot_regla(regla):
    if regla is None:
        return {}
    return {"id_original": regla.pk, "nombre": regla.nombre, "prioridad": regla.prioridad,
            "minimo_indice": str(regla.minimo_indice), "minimo_promedio": str(regla.minimo_promedio),
            "minima_mejora": str(regla.minima_mejora), "beneficio": regla.beneficio,
            "cupo": regla.cupo, "vigencia_dias": regla.vigencia_dias}


def evaluar_empresas(corte, meses, *, bloquear=False):
    periodo = periodo_evaluacion(corte, meses)
    empresas_qs, reglas_qs = Empresa.objects.order_by("pk"), ReglaEvaluacionCore.objects.filter(activa=True)
    if bloquear:
        empresas_qs, reglas_qs = empresas_qs.select_for_update(), reglas_qs.select_for_update()
    empresas, reglas = list(empresas_qs), list(reglas_qs)
    grupos = (Trabajo.objects.filter(estado=Trabajo.Estado.ENTREGADO,
                                     fecha_servicio__gte=periodo["inicio_base"], fecha_servicio__lte=periodo["fin"])
              .annotate(mes=TruncMonth("fecha_servicio")).values("empresa_id", "mes").annotate(cantidad=Count("pk")))
    conteos = {(g["empresa_id"], g["mes"].year, g["mes"].month): g["cantidad"] for g in grupos}
    cantidades = {e.pk: [conteos.get((e.pk, m.year, m.month), 0) for m in periodo["meses_actual"]] for e in empresas}
    total_general = sum(sum(v) for v in cantidades.values())
    maximo = max((sum(v) for v in cantidades.values()), default=0)
    filas = []
    for empresa in empresas:
        anterior = [conteos.get((empresa.pk, m.year, m.month), 0) for m in periodo["meses_base"]]
        fila = calcular_metricas(cantidades[empresa.pk], anterior, maximo, total_general)
        fila.update(empresa=empresa, empresa_nombre=empresa.nombre, empresa_activa=empresa.activa)
        regla = next((r for r in reglas if empresa.activa and fila["total_actual"] > 0
                      and fila["mejora"] is not None and fila["mejora"] >= r.minima_mejora
                      and fila["indice"] >= r.minimo_indice and fila["promedio"] >= r.minimo_promedio), None)
        fila.update(nivel=regla.nombre if regla else "", beneficio=regla.beneficio if regla else "",
                    cupo=regla.cupo if regla else 0, vigencia_dias=regla.vigencia_dias if regla else 0,
                    regla_snapshot=_snapshot_regla(regla))
        filas.append(fila)
    filas.sort(key=lambda f: (-f["total_actual"], f["empresa_nombre"].casefold()))
    puesto, anterior = 0, None
    for fila in filas:
        if fila["total_actual"] != anterior:
            puesto += 1
            anterior = fila["total_actual"]
        fila["puesto"] = puesto if fila["total_actual"] else None
    total_base = sum(f["total_anterior"] for f in filas)
    return {**periodo, "filas": filas, "total_actual": total_general, "total_anterior": total_base,
            "mejora_general": redondear(D(total_general - total_base) * CIEN / total_base) if total_base else None,
            "empresas_con_actividad": sum(f["total_actual"] > 0 for f in filas),
            "empresas_con_beneficio": sum(bool(f["nivel"]) for f in filas),
            "parametros": dict(PARAMETROS), "reglas": reglas, "guardado": False}


@transaction.atomic
def guardar_corte(corte, meses, usuario):
    if not es_administradora(usuario):
        raise PermissionDenied("Solo la administradora puede guardar un corte.")
    resultado = evaluar_empresas(corte, meses, bloquear=True)
    registro = CorteCore.objects.create(corte=corte, meses=meses, inicio=resultado["inicio"], fin=resultado["fin"],
        inicio_base=resultado["inicio_base"], fin_base=resultado["fin_base"], total_actual=resultado["total_actual"],
        total_anterior=resultado["total_anterior"], parametros=resultado["parametros"], creado_por=usuario)
    for fila in resultado["filas"]:
        datos = {campo: valor for campo, valor in fila.items() if campo != "empresa"}
        ResultadoCorteCore.objects.create(corte=registro, empresa=fila["empresa"], **datos)
    return registro


def leer_corte(registro):
    # Las fechas y los resultados se leen del archivo, sin volver a evaluar datos vivos.
    periodo = {"corte": registro.corte, "meses": registro.meses, "inicio": registro.inicio,
               "fin": registro.fin, "inicio_base": registro.inicio_base, "fin_base": registro.fin_base,
               "meses_actual": [desplazar_mes(registro.inicio, i) for i in range(registro.meses)],
               "meses_base": [desplazar_mes(registro.inicio_base, i) for i in range(registro.meses)]}
    filas = [{f.name: getattr(r, f.name) for f in ResultadoCorteCore._meta.fields if f.name not in ("corte", "id", "empresa")}
             for r in registro.resultados.all()]
    base = registro.total_anterior
    return {**periodo, "filas": filas, "total_actual": registro.total_actual, "total_anterior": base,
            "mejora_general": redondear(D(registro.total_actual - base) * CIEN / base) if base else None,
            "empresas_con_actividad": sum(f["total_actual"] > 0 for f in filas),
            "empresas_con_beneficio": sum(bool(f["nivel"]) for f in filas),
            "parametros": registro.parametros, "reglas": [], "guardado": True}


def datos_grafico(resultado):
    return {"etiquetas": [f"Mes {i + 1}" for i in range(resultado["meses"])],
            "empresas": [{"nombre": f["empresa_nombre"], "actual": f["mensual_actual"], "anterior": f["mensual_anterior"]} for f in resultado["filas"]],
            "actual": [sum(f["mensual_actual"][i] for f in resultado["filas"]) for i in range(resultado["meses"])],
            "anterior": [sum(f["mensual_anterior"][i] for f in resultado["filas"]) for i in range(resultado["meses"])]}
