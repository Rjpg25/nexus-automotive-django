"""Historial ficticio de 24 meses para explicar comparaciones de 3, 6 y 12 meses."""
import base64
from datetime import datetime, timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw

from nexus.core_services import evaluar_empresas
from nexus.models import Empresa, Trabajo
from nexus.permissions import es_administradora
from nexus.services import desplazar_mes


class Command(BaseCommand):
    help = "Añade empresas DEMO con crecimiento, estabilidad, descenso, irregularidad y falta de base."

    def add_arguments(self, parser):
        parser.add_argument("--usuario", required=True)
        parser.add_argument("--corte", help="Mes cerrado YYYY-MM; por defecto el último cerrado.")

    @transaction.atomic
    def handle(self, *args, **options):
        usuario = get_user_model().objects.filter(username=options["usuario"]).first()
        if usuario is None or not es_administradora(usuario):
            raise CommandError("Indica un usuario administrador activo existente.")
        corte = (timezone.localdate().replace(day=1) - timedelta(days=1)).replace(day=1)
        if options.get("corte"):
            try:
                corte = datetime.strptime(options["corte"], "%Y-%m").date()
            except ValueError as error:
                raise CommandError("El corte debe tener formato YYYY-MM.") from error
        if corte >= timezone.localdate().replace(day=1) or corte.year < 3:
            raise CommandError("Elige un mes cerrado con al menos dos años anteriores.")
        prefijo = f"DEMO EVAL {corte:%Y-%m} | "
        marca = f"DEMO_EVALUACION_{corte:%Y_%m}"
        if Empresa.objects.filter(nombre__startswith=prefijo).exists() or Trabajo.objects.filter(observaciones=marca).exists():
            self.stdout.write(self.style.WARNING("Ya existe este lote DEMO; no se duplicaron datos."))
            return
        imagen = Image.new("RGB", (500, 150), "white")
        dibujo = ImageDraw.Draw(imagen)
        dibujo.text((15, 10), "DEMO - FIRMA FICTICIA", fill="black")
        dibujo.line([(20, 110), (60, 40), (110, 100), (180, 50), (350, 100)], fill="black", width=4)
        salida = BytesIO()
        imagen.save(salida, format="PNG")
        firma = "data:image/png;base64," + base64.b64encode(salida.getvalue()).decode("ascii")
        casos = [
            ("Crecimiento Premium", [15] * 12 + [25, 28, 30, 32, 34, 36] + [45, 50, 55, 75, 90, 105], True),
            ("Crecimiento Plus", [12] * 12 + [20, 21, 22, 23, 24, 25] + [28, 30, 32, 42, 48, 54], True),
            ("Crecimiento Preferente", [8] * 12 + [12, 12, 13, 14, 15, 16] + [15, 18, 20, 25, 25, 25], True),
            ("Volumen estable", [30] * 24, True),
            ("Uso en descenso", [40] * 18 + [35, 30, 25, 20, 15, 10], True),
            ("Uso irregular", [15] * 18 + [0, 20, 50, 0, 25, 80], True),
            ("Sin base anterior", [0] * 21 + [10, 12, 15], True),
            ("Empresa inactiva", [10] * 18 + [20] * 6, False),
        ]
        secuencia = 0
        meses = [desplazar_mes(corte, i) for i in range(-23, 1)]
        empresas = []
        for nombre, cantidades, activa in casos:
            # Activar durante la construcción no es necesario: los datos son histórico de prueba.
            empresa = Empresa.objects.create(nombre=prefijo + nombre, activa=activa)
            empresas.append(empresa)
            for mes, cantidad in zip(meses, cantidades):
                for _ in range(cantidad):
                    secuencia += 1
                    Trabajo.objects.create(empresa=empresa, fecha_servicio=mes.replace(day=15),
                        patente=f"EV{secuencia:07d}", modelo="Vehículo DEMO", color="Gris",
                        servicio=Trabajo.Servicio.COMPLETO, observaciones=marca, creado_por=usuario,
                        estado=Trabajo.Estado.ENTREGADO, firmante="Firmante DEMO", tipo_firmante=Trabajo.TipoFirmante.EMPRESA,
                        firma=firma, entregado_en=timezone.now(), entregado_por=usuario)
        for i in range(5):
            Trabajo.objects.create(empresa=empresas[0], fecha_servicio=corte.replace(day=15),
                patente=f"EP{i:07d}", modelo="Pendiente DEMO", color="Gris", creado_por=usuario,
                servicio=Trabajo.Servicio.COMPLETO, observaciones=marca)
        for meses_periodo in (3, 6, 12):
            resultado = evaluar_empresas(corte, meses_periodo)
            filas = [f for f in resultado["filas"] if f["empresa_nombre"].startswith(prefijo)]
            self.stdout.write(f"{meses_periodo} meses: {sum(f['total_actual'] for f in filas)} entregados DEMO en el período.")
        self.stdout.write(self.style.SUCCESS(f"Lote completo: {len(empresas)} empresas, {secuencia} entregados y 5 pendientes. Corte: {corte:%Y-%m}."))
        self.stdout.write("Los nombres de escenario describen los datos; el nivel final depende de las reglas vigentes y de todas las empresas evaluadas.")
