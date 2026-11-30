from django.db import migrations


def cargar(apps, schema_editor):
    Regla = apps.get_model("nexus", "ReglaEvaluacionCore")
    # Propuesta académica editable; promedio mensual para comparar duraciones distintas.
    reglas = [
        ("Preferente", 1, "40", "15", "10", "Limpieza de cristales complementaria", 1),
        ("Plus", 2, "60", "30", "15", "Limpieza interior complementaria", 2),
        ("Premium", 3, "80", "50", "20", "Encerado complementario", 3),
    ]
    for nombre, prioridad, indice, promedio, mejora, beneficio, cupo in reglas:
        Regla.objects.get_or_create(nombre=nombre, defaults={"prioridad": prioridad,
            "minimo_indice": indice, "minimo_promedio": promedio, "minima_mejora": mejora,
            "beneficio": beneficio, "cupo": cupo, "vigencia_dias": 30, "activa": True})


class Migration(migrations.Migration):
    dependencies = [("nexus", "0003_evaluacion_periodos")]
    operations = [migrations.RunPython(cargar, migrations.RunPython.noop)]
