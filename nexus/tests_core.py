from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .core_forms import EvaluacionCoreForm, ReglaEvaluacionCoreForm
from .core_services import calcular_metricas, datos_grafico, evaluar_empresas, guardar_corte, leer_corte, periodo_evaluacion
from .models import CorteCore, Empresa, ReglaEvaluacionCore, ResultadoCorteCore, Trabajo
from .services import desplazar_mes
from .tests import firma_png


@override_settings(STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"}, "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class EvaluacionCoreTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_user("core_admin")
        cls.admin.groups.add(Group.objects.get(name="Administradora"))
        cls.operador = get_user_model().objects.create_user("core_operador")
        cls.operador.groups.add(Group.objects.get(name="Operador"))
        cls.empresa = Empresa.objects.create(nombre="Empresa evaluada")
        cls.corte = (timezone.localdate().replace(day=1) - timedelta(days=1)).replace(day=1)
        cls.firma = firma_png()

    def trabajo(self, fecha, empresa=None, entregado=True):
        datos = {"empresa": empresa or self.empresa, "fecha_servicio": fecha, "patente": "CORE123",
                 "modelo": "Vehículo prueba", "color": "Gris", "servicio": "completo", "creado_por": self.operador}
        if entregado:
            datos.update(estado=Trabajo.Estado.ENTREGADO, firma=self.firma, firmante="Persona de prueba",
                         tipo_firmante="empresa", entregado_en=timezone.now(), entregado_por=self.admin)
        return Trabajo.objects.create(**datos)

    def test_periodos_iguales_sin_solaparse_y_cruzan_anio(self):
        for meses in (3, 6, 12):
            p = periodo_evaluacion(date(2026, 1, 1), meses)
            self.assertEqual(len(p["meses_actual"]), meses)
            self.assertEqual(len(p["meses_base"]), meses)
            self.assertEqual(p["fin_base"] + timedelta(days=1), p["inicio"])
            self.assertEqual(p["fin"], date(2026, 1, 31))
        self.assertEqual(periodo_evaluacion(date(2026, 1, 1), 3)["inicio_base"], date(2025, 8, 1))

    def test_periodo_rechaza_actual_futuro_y_duraciones_falsificadas(self):
        for corte, meses in [(timezone.localdate().replace(day=1), 3), (self.corte, 4), (self.corte, "6"), (self.corte.replace(day=2), 3), (date(1, 1, 1), 12)]:
            with self.subTest(corte=corte, meses=meses), self.assertRaises(ValidationError):
                periodo_evaluacion(corte, meses)
        form = EvaluacionCoreForm({"corte": self.corte.strftime("%Y-%m"), "meses": "4"})
        self.assertFalse(form.is_valid())

    def test_metricas_exactas_y_formulas_del_indice(self):
        m = calcular_metricas([40, 40, 40], [30, 30, 30], 180, 300)
        self.assertEqual(m["mejora"], Decimal("33.33"))
        self.assertEqual(m["promedio"], 40)
        self.assertEqual(m["desviacion"], 0)
        self.assertEqual(m["constancia"], 100)
        self.assertEqual(m["indice"], Decimal("60.00"))
        self.assertEqual(m["participacion"], 40)

    def test_constancia_penaliza_irregularidad_con_mismo_total(self):
        uniforme = calcular_metricas([20, 20, 20], [10, 10, 10], 60, 120)
        irregular = calcular_metricas([0, 0, 60], [10, 10, 10], 60, 120)
        self.assertLess(irregular["constancia"], uniforme["constancia"])
        self.assertLess(irregular["indice"], uniforme["indice"])

    def test_base_cero_no_inventa_crecimiento_y_total_cero_no_divide(self):
        nuevo = calcular_metricas([10, 10, 10], [0, 0, 0], 30, 30)
        self.assertIsNone(nuevo["mejora"])
        self.assertEqual(nuevo["puntaje_mejora"], 0)
        vacio = calcular_metricas([0] * 3, [0] * 3, 0, 0)
        self.assertEqual(vacio["indice"], 0)
        self.assertEqual(vacio["constancia"], 0)

    def test_tope_del_puntaje_no_oculta_porcentaje_real_y_descenso(self):
        alto = calcular_metricas([100, 100, 100], [1, 1, 1], 300, 300)
        self.assertEqual(alto["mejora"], 9900)
        self.assertEqual(alto["puntaje_mejora"], 100)
        self.assertEqual(alto["indice"], 100)
        bajo = calcular_metricas([10, 10, 10], [20, 20, 20], 30, 30)
        self.assertEqual(bajo["mejora"], -50)
        self.assertEqual(bajo["puntaje_mejora"], 0)

    def test_metricas_rechazan_entrada_inconsistente(self):
        for a, b, m, t in [([], [], 0, 0), ([1], [1, 1], 2, 2), ([-1], [1], 1, 1), ([True], [1], 1, 1), ([3], [1], 1, 3)]:
            with self.assertRaises(ValidationError):
                calcular_metricas(a, b, m, t)

    def test_conteos_solo_entregados_fecha_servicio_y_limites(self):
        p = periodo_evaluacion(self.corte, 3)
        self.trabajo(p["inicio"])
        self.trabajo(p["fin"])
        self.trabajo(p["inicio_base"])
        self.trabajo(p["fin_base"])
        self.trabajo(p["inicio"], entregado=False)
        self.trabajo(p["inicio_base"] - timedelta(days=1))
        fila = evaluar_empresas(self.corte, 3)["filas"][0]
        self.assertEqual(fila["total_actual"], 2)
        self.assertEqual(fila["total_anterior"], 2)
        self.assertEqual(fila["mensual_actual"], [1, 0, 1])
        self.assertEqual(fila["mejora"], 0)

    def test_ranking_denso_inactivas_y_sin_actividad(self):
        otra = Empresa.objects.create(nombre="Otra", activa=False)
        Empresa.objects.create(nombre="Sin uso")
        for e in (self.empresa, otra):
            self.trabajo(self.corte, empresa=e)
        r = evaluar_empresas(self.corte, 3)
        self.assertEqual([f["puesto"] for f in r["filas"]], [1, 1, None])
        self.assertEqual(r["total_actual"], 2)
        self.assertTrue(all(not f["nivel"] for f in r["filas"]))

    def test_consulta_no_tiene_n_mas_uno(self):
        Empresa.objects.bulk_create([Empresa(nombre=f"Empresa {i}") for i in range(20)])
        with self.assertNumQueries(3):
            resultado = evaluar_empresas(self.corte, 6)
        self.assertEqual(len(resultado["filas"]), 21)

    def test_beneficio_exige_todos_criterios_y_mayor_prioridad(self):
        ReglaEvaluacionCore.objects.all().delete()
        ReglaEvaluacionCore.objects.create(nombre="Base", prioridad=1, minimo_indice=0, minimo_promedio=1,
            minima_mejora=0, beneficio="Extra base", cupo=1)
        superior = ReglaEvaluacionCore.objects.create(nombre="Superior", prioridad=2, minimo_indice=50,
            minimo_promedio=1, minima_mejora=50, beneficio="Extra superior", cupo=2)
        self.trabajo(desplazar_mes(self.corte, -3))
        self.trabajo(self.corte)
        self.trabajo(self.corte)
        self.trabajo(self.corte)
        fila = evaluar_empresas(self.corte, 3)["filas"][0]
        self.assertEqual(fila["nivel"], "Superior")
        superior.minimo_promedio = 20
        superior.save()
        self.assertEqual(evaluar_empresas(self.corte, 3)["filas"][0]["nivel"], "Base")
        self.empresa.activa = False
        self.empresa.save()
        self.assertFalse(evaluar_empresas(self.corte, 3)["filas"][0]["nivel"])

    def test_sin_base_no_recibe_beneficio_aunque_regla_sea_permisiva(self):
        ReglaEvaluacionCore.objects.all().delete()
        ReglaEvaluacionCore.objects.create(nombre="Prueba", minimo_indice=0, minimo_promedio=1,
            minima_mejora=0, beneficio="Extra", cupo=1)
        for _ in range(3):
            self.trabajo(self.corte)
        self.assertFalse(evaluar_empresas(self.corte, 3)["filas"][0]["nivel"])

    def test_umbral_inclusivo_y_regla_inactiva_no_aplica(self):
        ReglaEvaluacionCore.objects.all().delete()
        for mes in range(-5, 1):
            for _ in range(1 if mes < -2 else 2):
                self.trabajo(desplazar_mes(self.corte, mes))
        regla = ReglaEvaluacionCore.objects.create(nombre="En el límite", minimo_indice=100,
            minimo_promedio=2, minima_mejora=100, beneficio="Extra", cupo=1)
        self.assertEqual(evaluar_empresas(self.corte, 3)["filas"][0]["nivel"], "En el límite")
        regla.activa = False
        regla.save()
        self.assertFalse(evaluar_empresas(self.corte, 3)["filas"][0]["nivel"])

    def test_criterio_usa_promedio_mensual_para_distintas_duraciones(self):
        self.assertEqual(calcular_metricas([20] * 3, [10] * 3, 60, 60)["promedio"],
                         calcular_metricas([20] * 6, [10] * 6, 120, 120)["promedio"])

    def test_corte_conserva_nombre_metricas_y_regla_luego_de_cambios(self):
        ReglaEvaluacionCore.objects.all().delete()
        regla = ReglaEvaluacionCore.objects.create(nombre="Original", minimo_indice=0, minimo_promedio=1,
            minima_mejora=0, beneficio="Beneficio original", cupo=2)
        for _ in range(3):
            self.trabajo(self.corte)
        self.trabajo(desplazar_mes(self.corte, -3))
        registro = guardar_corte(self.corte, 3, self.admin)
        antes = leer_corte(registro)["filas"][0]
        self.empresa.nombre = "Nombre cambiado"
        self.empresa.save()
        regla.delete()
        self.trabajo(self.corte)
        despues = leer_corte(registro)["filas"][0]
        self.assertEqual(antes, despues)
        self.assertEqual(despues["empresa_nombre"], "Empresa evaluada")
        self.assertEqual(despues["nivel"], "Original")
        self.assertEqual(despues["cupo"], 2)
        self.assertEqual(despues["total_actual"], 3)
        self.assertEqual(evaluar_empresas(self.corte, 3)["total_actual"], 4)

    def test_corte_unico_por_mes_y_duracion(self):
        guardar_corte(self.corte, 3, self.admin)
        with self.assertRaises(ValidationError):
            guardar_corte(self.corte, 3, self.admin)
        guardar_corte(self.corte, 6, self.admin)
        self.assertEqual(CorteCore.objects.count(), 2)

    def test_transaccion_revierte_si_un_resultado_no_se_puede_guardar(self):
        with patch.object(ResultadoCorteCore.objects, "create", side_effect=ValidationError("fallo de prueba")):
            with self.assertRaises(ValidationError):
                guardar_corte(self.corte, 3, self.admin)
        self.assertEqual(CorteCore.objects.count(), 0)

    def test_modelos_no_permiten_editar_el_corte_guardado(self):
        corte = guardar_corte(self.corte, 3, self.admin)
        with self.assertRaises(ValidationError):
            corte.save()
        with self.assertRaises(ValidationError):
            corte.resultados.first().save()

    def test_servicio_de_guardado_tambien_exige_admin(self):
        with self.assertRaises(PermissionDenied):
            guardar_corte(self.corte, 3, self.operador)

    def test_regla_limites_en_modelo_formulario_y_base(self):
        datos = {"nombre": "Nueva", "prioridad": 1, "minimo_indice": 101, "minimo_promedio": 1,
                 "minima_mejora": 10, "beneficio": "Extra", "cupo": 1, "vigencia_dias": 30, "activa": True}
        self.assertFalse(ReglaEvaluacionCoreForm(datos).is_valid())
        with self.assertRaises(ValidationError):
            ReglaEvaluacionCore.objects.create(**datos)
        regla = ReglaEvaluacionCore.objects.first()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ReglaEvaluacionCore.objects.filter(pk=regla.pk).update(minimo_indice=101)

    def test_http_permisos_metodos_csrf_y_guardado_repetido(self):
        self.assertEqual(self.client.get(reverse("nexus:core_evaluar")).status_code, 302)
        self.client.force_login(self.operador)
        for ruta in ("nexus:core_evaluar", "nexus:core_cortes", "nexus:core_reglas"):
            self.assertEqual(self.client.get(reverse(ruta)).status_code, 403)
        self.assertEqual(self.client.post(reverse("nexus:core_corte_guardar"), {}).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("nexus:core_corte_guardar")).status_code, 405)
        datos = {"corte": self.corte.strftime("%Y-%m"), "meses": 3}
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(reverse("nexus:core_corte_guardar"), datos).status_code, 403)
        for _ in range(2):
            self.assertEqual(self.client.post(reverse("nexus:core_corte_guardar"), datos).status_code, 302)
        self.assertEqual(CorteCore.objects.count(), 1)

    def test_plantillas_3_6_12_y_corte_guardado(self):
        self.client.force_login(self.admin)
        for meses in (3, 6, 12):
            response = self.client.get(reverse("nexus:core_evaluar"), {"corte": self.corte.strftime("%Y-%m"), "meses": meses})
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Índice Nexus")
            self.assertEqual(len(response.context["resultado"]["meses_actual"]), meses)
        self.assertEqual(self.client.get(reverse("nexus:core_evaluar"), {"corte": "invalido", "meses": "4"}).status_code, 200)
        registro = guardar_corte(self.corte, 3, self.admin)
        for nombre in ("nexus:core_cortes", "nexus:core_reglas", "nexus:core_regla_crear"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)
        self.assertContains(self.client.get(reverse("nexus:core_corte_detalle", args=[registro.pk])), "Histórico guardado")
        self.assertEqual(len(datos_grafico(leer_corte(registro))["actual"]), 3)

    def test_crud_reglas_rechaza_post_alterado_y_normaliza_duplicados(self):
        datos = {"nombre": "Extra de prueba", "prioridad": 4, "minimo_indice": 75,
                 "minimo_promedio": 20, "minima_mejora": 15, "beneficio": "Extra prueba",
                 "cupo": 1, "vigencia_dias": 30, "activa": "on"}
        self.client.force_login(self.operador)
        self.assertEqual(self.client.post(reverse("nexus:core_regla_crear"), datos).status_code, 403)
        self.client.force_login(self.admin)
        url = reverse("nexus:core_regla_crear")
        self.assertEqual(self.client.post(url, {**datos, "minimo_indice": 101}).status_code, 200)
        self.assertFalse(ReglaEvaluacionCore.objects.filter(nombre=datos["nombre"]).exists())
        self.assertEqual(self.client.post(url, datos).status_code, 302)
        regla = ReglaEvaluacionCore.objects.get(nombre=datos["nombre"])
        self.assertEqual(self.client.post(url, {**datos, "nombre": "  EXTRA  de prueba  "}).status_code, 200)
        self.assertEqual(ReglaEvaluacionCore.objects.filter(nombre=datos["nombre"]).count(), 1)
        datos["cupo"] = 2
        self.assertEqual(self.client.post(reverse("nexus:core_regla_editar", args=[regla.pk]), datos).status_code, 302)
        regla.refresh_from_db()
        self.assertEqual(regla.cupo, 2)
        self.assertEqual(self.client.get(reverse("nexus:core_regla_eliminar", args=[regla.pk])).status_code, 200)
        self.assertTrue(ReglaEvaluacionCore.objects.filter(pk=regla.pk).exists())
        self.assertEqual(self.client.post(reverse("nexus:core_regla_eliminar", args=[regla.pk])).status_code, 302)
        self.assertFalse(ReglaEvaluacionCore.objects.filter(pk=regla.pk).exists())
