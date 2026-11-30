# Nexus Automotive · Administración con Django y Bootstrap

Administración web que alimenta el CORE de Nexus Automotive. Integra el login del proyecto `crud-login-django` con empresas, trabajos, entregas firmadas y beneficios. La ampliación permite **comparar períodos de 3, 6 o 12 meses, evaluar mejora y constancia, calcular un beneficio extra y guardar cortes históricos**.

**Autor:** Ricardo José Piñango González · Ingeniería en Software · UDLA · Ingeniería Web.

## Entrega y alcance

Esta versión implementa la administración, el comparativo original por volumen y la evaluación por períodos. Los cálculos, validaciones y permisos se ejecutan en Python; JavaScript dibuja el gráfico y captura la firma.

| Directriz académica | Implementación | Evidencia |
| --- | --- | --- |
| Login integrado | `LoginView`, `LogoutView` por POST y sesiones de Django | `config/urls.py` y `templates/registration/login.html` |
| Administración MVC basada en el CORE | CRUD de empresas, trabajos y reglas, entrega firmada y auditoría | App `nexus` y plantillas Bootstrap |
| Validación sensible en back-end | Fecha del servicio no futura; firma obligatoria al entregar; umbrales, cupos y vigencias positivos; umbral activo único | `validators.py`, `models.py`, formularios y pruebas sin JS |
| Referencias mediante selección | Empresa es una FK y se elige por nombre en un `ModelChoiceField` | `TrabajoForm`: queryset de empresas permitidas |
| Control de roles en servidor | Operadora no accede a empresas, reglas, entregas ni comparativo aunque escriba la URL | `permissions.py` y decoradores `acceso` |
| Código versionado y README | Repositorio de Nexus Automotive, rama `main` | Historial Git y este archivo |
| Configuración de despliegue | PostgreSQL, Gunicorn, WhiteNoise, variables de entorno y health check | `render.yaml`, `build.sh`, `start.sh` |
| Video | Demostración de la administración y sus validaciones | Pendiente de grabación y publicación |

**Ampliación del CORE:** preparada para comprobarse en local antes de integrarla a `main` y publicar esa versión. Los enlaces de la entrega se registran en las secciones de despliegue y video.

## Funciones

- Login y cierre de sesión; navegación según rol.
- Resumen del lavadero con contadores consultados desde la base.
- Empresas: crear, listar, buscar, editar, activar/desactivar y eliminar si no tienen trabajos.
- Trabajos: crear, listar con filtros y paginación, ver detalle y corregir con motivo obligatorio y auditoría.
- Una empresa activa se selecciona mediante dropdown. El POST de una empresa inexistente o inactiva es rechazado. Un trabajo histórico conserva su empresa aunque después se desactive.
- La patente se normaliza a mayúsculas sin espacios ni guiones y exige entre 5 y 10 caracteres alfanuméricos, con letras y números. Es una regla operativa general; no valida una matrícula contra un registro gubernamental.
- Entrega: nombre y tipo de firmante, firma dibujada, responsable y fecha de confirmación.
- El servidor comprueba que la firma sea un PNG de tamaño acotado y tenga trazos visibles. No autentica biométricamente la identidad ni produce una firma criptográfica.
- Un trabajo entregado se conserva; su corrección solo corresponde a la administradora. Un pendiente puede corregirse por ambos roles y eliminarse por la administradora.
- Reglas: CRUD de nivel, mínimo, beneficio, cupo, vigencia y estado.
- Comparativo: tres meses completos por fecha del servicio, solo entregados, ranking denso, participación, variación y mayor umbral aplicable. Conserva empresas inactivas y sin actividad.
- Evaluación de empresas: período completo de 3, 6 o 12 meses contra el período anterior de igual duración, evolución mensual, índice de 0 a 100 y beneficio por desempeño.
- Cortes: historial con cantidades, nombre y estado de cada empresa, métricas, versión de fórmula y criterios del beneficio guardados en una transacción.

El historial conserva resultados de evaluación; el flujo de aprobación, la asignación definitiva con fecha de vencimiento, los canjes y la exportación Excel quedan para una etapa posterior. La sincronización con MAUI/Firebase no se implementa en esta entrega. Los precios, cobros y facturación siguen fuera del alcance.

## Instalar en Windows / VS Code

Probado con Python 3.12 y Django 5.2.19. El proyecto anterior usaba 5.2.17; esta rama fija una revisión posterior de la misma serie.

Abre una terminal PowerShell en la carpeta del proyecto. Si descargaste un ZIP, extráelo antes; no lo ejecutes desde dentro del comprimido.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copia la clave generada a `DJANGO_SECRET_KEY=` dentro de `.env`. Mantén `DJANGO_DEBUG=true` solo en desarrollo. La clave se genera en tu equipo; nunca se sube a Git.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py preparar_nexus --demo
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver --noreload
```

Abre **http://127.0.0.1:8000/** e inicia sesión con el superusuario que acabas de crear. No hay una contraseña universal incluida en el proyecto.

`--demo` añade únicamente cinco empresas ficticias: Andes Rent, Costa Drive, Sierra Móvil, Ruta Express y MoviCar. No inventa servicios ni firmas. Las tres reglas iniciales se crean una sola vez con una migración de datos. Reiniciar o volver a desplegar no restaura reglas que hayas cambiado o eliminado.

## Instalar en Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
# Pega la clave generada en DJANGO_SECRET_KEY dentro de .env.
.venv/bin/python manage.py migrate
.venv/bin/python manage.py preparar_nexus --demo
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver --noreload
```

## Roles y usuarios

| Operación | Administradora / superusuario | Operador |
| --- | --- | --- |
| Resumen, listar y consultar trabajos | Sí | Sí |
| Registrar trabajo y corregir pendiente con motivo | Sí | Sí |
| Corregir entregado con motivo | Sí | No |
| Confirmar entrega con firma | Sí | No |
| Eliminar pendiente | Sí | No |
| Empresas, reglas y comparativo | Sí | No |
| Evaluar empresas y guardar / consultar cortes | Sí | No |
| Gestión técnica de cuentas y grupos | Superusuario | No |

Las autorizaciones se comprueban en cada vista, antes de leer o escribir datos. Ocultar botones no es el control de seguridad. `is_staff` por sí solo no concede el rol de administradora de Nexus.

Para crear una cuenta operativa, entra como superusuario a **`/admin/auth/user/`**. Crea un usuario con su propia contraseña y asígnale uno de los grupos `Administradora` u `Operador`. Una cuenta sin grupo ni condición de superusuario recibe acceso denegado. Para cuentas operativas no necesitas activar el acceso al admin técnico.

## Datos y relación con MVC

Django utiliza MVT. Su `View` recibe y procesa solicitudes; su `Template` representa la vista de presentación del enfoque MVC. La lógica de negocio compartida se separa en validadores, modelos y servicios.

| Archivo / carpeta | Responsabilidad |
| --- | --- |
| `config/settings.py` | Entorno, base de datos, sesiones, estáticos y seguridad |
| `config/urls.py` | Login, logout, admin técnico y rutas de Nexus |
| `nexus/models.py` | Empresa, Trabajo, reglas de volumen y desempeño, Correccion, CorteCore y ResultadoCorteCore |
| `nexus/validators.py` | Fecha, patente e imagen de firma |
| `nexus/forms.py` | Formularios, dropdown de FK y campos permitidos |
| `nexus/permissions.py` | Acceso de administradora y operador |
| `nexus/views.py` | Coordinación de altas, consultas, correcciones, entregas y eliminaciones |
| `nexus/services.py` | Cálculo del comparativo de tres meses |
| `nexus/core_services.py` | Períodos, crecimiento, desviación, índice, selección de beneficio y archivo de cortes |
| `nexus/core_forms.py` / `nexus/core_views.py` | Filtros validados, permisos, CRUD de criterios y consultas del nuevo CORE |
| `nexus/migrations/` | Esquema y datos iniciales versionados |
| `templates/nexus/` | Pantallas administrativas |
| `templates/registration/login.html` | Login integrado |
| `static/nexus/` | Estilo Nexus y recuadro de firma |
| `static/vendor/` | Bootstrap 5.3.8 local; no necesita un CDN al usar la web |
| `nexus/tests.py` | Pruebas de acceso, integridad y reglas del negocio |
| `nexus/tests_core.py` | Métricas, límites, reglas, cortes, transacciones, permisos y consultas del nuevo CORE |

El modelo usa el usuario de Django para creador, entregador y autor de correcciones. Esas relaciones se asignan desde la sesión del servidor; no se escriben como IDs en un input. En la creación de usuarios, la relación con grupos usa el selector del administrador de Django. No se agrega una jerarquía artificial de país/provincia porque el modelo aprobado no la necesita.

El antiguo módulo `productos/` se conserva como referencia del proyecto base, pero está fuera de las aplicaciones instaladas, de las rutas y de la navegación de Nexus. Sus plantillas no interfieren con las nuevas.

## Validaciones del CORE

1. `validar_fecha_servicio` rechaza fechas futuras, que distorsionarían el período del ranking.
2. `TrabajoForm` comprueba la FK contra empresas activas; preserva la empresa histórica al editar un trabajo asociado a una empresa que después se desactivó.
3. `Trabajo.clean` impide entregas parciales. `ValidatedModel.save` llama a `full_clean` antes de guardar, también fuera del formulario.
4. `validar_firma` decodifica el PNG en Python, limita sus dimensiones y rechaza imágenes vacías o archivos falsos. El servidor no confía en el valor del campo oculto.
5. `ReglaBeneficio` exige mínimo, cupo y vigencia positivos; un índice único condicional impide mínimos activos repetidos.
6. La base contiene una restricción para que un estado entregado incluya firmante, tipo, firma, fecha y responsable. Las FK usan `PROTECT` para conservar referencias operativas.
7. Las correcciones y entregas se guardan en transacciones. En PostgreSQL se bloquea el trabajo durante la operación para evitar entregas simultáneas.
8. Las escrituras usan POST con CSRF. El estado, creador y responsable no se aceptan del formulario de creación.

Los formularios administrativos llevan `novalidate` intencionalmente: los mensajes de rechazo se obtienen del back-end y pueden demostrarse incluso sin validación HTML o JS. La captura del dibujo sí usa JavaScript, y una solicitud sin firma válida continúa siendo rechazada en Python.

## Reglas iniciales y comparativo

| Nivel | Mínimo en tres meses | Beneficio | Cupo | Vigencia propuesta |
| --- | --- | --- | --- | --- |
| Preferente | 50 | Limpieza de cristales complementaria | 1 | 30 días |
| Plus | 100 | Limpieza de cristales complementaria | 2 | 30 días |
| Premium | 150 | Limpieza de cristales complementaria | 3 | 30 días |

Son parámetros propuestos en el análisis, editables por la administradora. El mayor umbral cumplido determina el nivel, sin acumular niveles ni limitar los beneficios al top 3. Menos de 50 lavados queda sin beneficio con estas reglas iniciales.

En **Volumen mensual** se conserva el comparativo original. Selecciona el último mes cerrado. Si el corte es septiembre de 2026 se evalúan julio, agosto y septiembre, usando la fecha del servicio. Los pendientes no cuentan. Una nueva visita con la misma patente es otro trabajo válido: no se cuentan vehículos únicos.

Participación = total de la empresa / total de todas las empresas × 100. Variación = (último mes − primer mes) / primer mes × 100. Se controlan los ceros; los empates comparten puesto con ranking denso, por ejemplo 1, 1, 2. Esta consulta es dinámica; no equivale a una evaluación aprobada archivada.

## Nuevo CORE: evaluación de empresas

Entra como administradora a **Evaluación de empresas** (`/core/evaluar/`). Selecciona el último mes que quieras incluir y la duración: **3, 6 o 12 meses**. Solo se permiten meses ya cerrados. Cada período se compara con los meses inmediatamente anteriores, sin solapamiento y con la misma duración.

Ejemplo con corte **octubre de 2026**:

| Duración | Período evaluado | Base de comparación |
| --- | --- | --- |
| 3 meses | Agosto–octubre 2026 | Mayo–julio 2026 |
| 6 meses | Mayo–octubre 2026 | Noviembre 2025–abril 2026 |
| 12 meses | Noviembre 2025–octubre 2026 | Noviembre 2024–octubre 2025 |

Se cuentan trabajos `ENTREGADO` según `fecha_servicio`. Un pendiente no suma. Un mes sin entregas vale cero y permanece en el cálculo; no se omite para mejorar artificialmente el promedio o la constancia. El gráfico permite seleccionar una empresa y comparar la posición de cada mes en ambos períodos.

### Fórmulas de la propuesta académica `nexus-v1`

Para una empresa, `A` es el total actual, `B` el anterior, `n` la duración y `x` las cantidades mensuales actuales. `M` es el mayor total actual observado entre todas las empresas y `T` el volumen total actual del lavadero.

| Medida | Fórmula | Interpretación |
| --- | --- | --- |
| Mejora (%) | `100 × (A − B) / B` | Cuánto creció o descendió el uso frente a la base |
| Promedio mensual (μ) | `A / n` | Volumen mensual comparable entre duraciones |
| Desviación poblacional (σ) | `raíz(Σ(x − μ)² / n)` | Dispersión de las entregas entre meses |
| Constancia (C) | `100 / (1 + σ / μ)` | Uso uniforme = 100; distribución irregular obtiene menos |
| Puntaje de volumen (V) | `100 × A / M` | Uso respecto a la empresa de mayor volumen |
| Puntaje de mejora (G) | `máximo(0, mínimo(100, mejora))` | Normaliza el crecimiento al intervalo 0–100 |
| **Índice Nexus (I)** | **`0,40 × V + 0,40 × G + 0,20 × C`** | Combina volumen, crecimiento y constancia |
| Participación (%) | `100 × A / T` | Porción del volumen total aportada por la empresa |

Los pesos **40/40/20 son una decisión académica propuesta**, no una fórmula indicada por el profesor ni un indicador estadístico validado. Se definen en `core_services.PARAMETROS`, se muestran en pantalla y se copian a cada corte. Un cambio de fórmula debe usar una versión nueva; cambiar los criterios de beneficio se hace desde su formulario.

Los cálculos utilizan `Decimal`. Se conserva precisión durante la varianza y la raíz; promedio, desviación y componentes se redondean a dos decimales con `ROUND_HALF_UP`. El índice usa los componentes redondeados y los criterios se comparan con los valores visibles.

**Casos importantes:**

- Si `B = 0`, se muestra **Sin base**, se asigna 0 al puntaje de mejora y no se concede beneficio por desempeño. No se inventa un crecimiento del 100 %.
- Si `A = 0`, promedio y constancia valen 0. Si `M` o `T` valen 0, su cociente se resuelve como 0.
- Una mejora de 250 % se muestra como 250 %, pero aporta como máximo 100 al componente de mejora. Un descenso tiene puntaje de mejora 0 y conserva su porcentaje negativo en la tabla.
- Las empresas inactivas conservan sus entregas en totales, ranking y referencia de volumen, pero no reciben el beneficio extra.
- El ranking es denso **por cantidad de entregados**; el índice es otra medida. Dos empresas pueden intercambiar posiciones según se mire volumen o desempeño.
- El índice de volumen es relativo a las empresas del período. La aparición de otra empresa con mayor uso puede cambiar una consulta dinámica; un corte ya guardado conserva el resultado anterior. Los períodos consecutivos no corrigen estacionalidad.

Ejemplo: una empresa pasa de **90 a 120** entregados, distribuidos como **40, 40, 40**. Si el máximo observado es 180, su mejora es 33,33 %, volumen 66,67 y constancia 100. El índice resulta **60,00**. Si reparte los mismos 120 como 0, 0, 120, su constancia baja a 41,42 y su índice a 48,28. Así se distingue un crecimiento sostenido de un pico aislado.

### Beneficio extra por desempeño

En **Criterios de beneficio** (`/core/beneficios/`) la administradora crea, edita, desactiva o elimina reglas. Se deben cumplir **todos** los mínimos y se elige la regla de mayor prioridad; los cupos de distintos niveles no se suman.

| Nivel inicial | Prioridad | Índice mínimo | Promedio mínimo / mes | Mejora mínima | Cupo extra | Vigencia propuesta |
| --- | --- | --- | --- | --- | --- | --- |
| Preferente | 1 | 40 | 15 | 10 % | 1 | 30 días |
| Plus | 2 | 60 | 30 | 15 % | 2 | 30 días |
| Premium | 3 | 80 | 50 | 20 % | 3 | 30 días |

La migración `0004` crea estas reglas una sola vez. `migrate` no las restaura en cada arranque. Los criterios son editables y están separados de `ReglaBeneficio`, que sigue alimentando el comparativo original. No se mezclan automáticamente los cupos de ambas evaluaciones. Cupo y vigencia son la propuesta del beneficio calculado: todavía no se emiten cupones ni se registran canjes o vencimientos reales.

El servidor rechaza índices fuera de 0–100, prioridad fuera de 1–100, promedio menor que 1, mejora mínima fuera de 0–1000 y cupo o vigencia menores que 1. La base refuerza esos rangos con restricciones. El nombre de nivel es único sin distinguir mayúsculas y espacios de separación normalizados.

### Cortes e historial

**Guardar corte** recalcula con los datos vigentes y guarda en una transacción `CorteCore` y una fila `ResultadoCorteCore` por empresa. Existe un único corte por mes y duración; repetir el envío abre el mismo corte.

Se archivan fechas, totales, nombre y estado de la empresa, ambas series mensuales, métricas, puesto, parámetros y versión de fórmula, nivel elegido y todos los criterios de esa regla. Después puedes renombrar una empresa, corregir servicios o cambiar/eliminar una regla: **el corte conserva sus valores guardados**. La consulta dinámica refleja los cambios actuales.

El historial se consulta en `/core/cortes/`. La aplicación y el admin técnico lo muestran sin edición ni eliminación; `save()` y `delete()` también rechazan cambios en instancias guardadas. No es una garantía de inmutabilidad frente a un acceso directo a SQL, `QuerySet.update()` o manipulación de la base. Las FK con `PROTECT` conservan las referencias.

En PostgreSQL el guardado bloquea las filas de empresas y reglas seleccionadas mientras calcula. La agregación de servicios usa una consulta, sin una consulta adicional por empresa. Estas protecciones no equivalen a aislar cualquier escritura externa que omita los servicios de la aplicación. Las pruebas incluidas se ejecutaron con SQLite; conviene validar también el despliegue con PostgreSQL antes de publicar.

### Datos ficticios para presentar el CORE

Con un usuario administrador existente y el servidor local detenido (`Ctrl+C`):

```powershell
.\.venv\Scripts\python.exe manage.py cargar_demo_evaluaciones --usuario Ricardo
```

Opcionalmente fija un corte cerrado con `--corte 2026-10`. El comando agrega **24 meses** de servicios ficticios, suficientes para comparar dos períodos de 12 meses, ocho empresas identificadas como `DEMO EVAL` y cinco pendientes que no deben contar. Contiene crecimiento, estabilidad, descenso, uso irregular, falta de base e inactividad. Las firmas están marcadas como ficticias. No borra datos previos ni cambia contraseñas; repetir el mismo lote no lo duplica.

Los nombres de los escenarios no fuerzan el nivel: el resultado depende de las reglas actuales y del volumen de todas las empresas, incluidos otros datos de tu base. Antes de archivar un corte definitivo, revisa el resultado con los datos que quieras presentar.

### Actualizar una instalación existente

Detén `runserver` con `Ctrl+C`. Conserva `.env`, tu usuario y tu base. Si usas SQLite local, haz una copia antes de migrar:

```powershell
Copy-Item db.sqlite3 db.sqlite3.antes-core.bak
# Después de incorporar los archivos de esta ampliación:
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test nexus
.\.venv\Scripts\python.exe manage.py runserver --noreload
```

El respaldo anterior coincide con la exclusión `db.sqlite3*` del repositorio. No vuelvas a copiar `.env.example` sobre tu configuración ni necesitas crear otra cuenta. La migración añade tablas; conserva empresas, usuarios y trabajos existentes.

## Verificación

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test nexus --verbosity 2
```

Las pruebas cubren login, logout por POST, CSRF, roles, dropdown, FK falsificada o inactiva, fecha futura mediante POST y `save`, normalización de patente, campos de sesión manipulados, firmas inválidas o vacías, entregas repetidas, restricción de integridad, correcciones auditadas, protección del historial, umbrales y nombres duplicados, cálculo del comparativo y cambio de año.

`tests_core.py` añade períodos iguales y sin solapamiento, ceros, desviación y ponderación, tope del puntaje de mejora, selección de reglas y límites inclusivos, filtros por fecha/estado, ranking, número de consultas, CRUD y POST manipulado, cortes únicos, conservación del snapshot y reversión de toda la operación ante un fallo.

Las pruebas automáticas comprueban las rutas y plantillas con el cliente de pruebas de Django. Para la demostración también se revisan las operaciones desde el navegador.

Para comprobar la configuración de producción, define `DJANGO_DEBUG=false`, una clave fuerte y los hosts del servidor antes de ejecutar `python manage.py check --deploy --fail-level WARNING`. Los archivos estáticos se preparan con `python manage.py collectstatic --noinput`.

## Repositorio y rama principal

[Repositorio de Nexus Automotive](https://github.com/Rjpg25/nexus-automotive-django)

La rama principal es `main`. El proyecto toma como base el login y CRUD de productos desarrollado anteriormente y añade la administración específica de Nexus Automotive.

El repositorio excluye `.env`, `.venv`, SQLite y la carpeta local `docs/`. La configuración de ejemplo se conserva en `.env.example`. Los saltos de línea de los archivos de texto se normalizan a LF mediante `.gitattributes`.

## Despliegue en Render

La publicación utiliza una aplicación Python con PostgreSQL, Gunicorn y WhiteNoise. `render.yaml` configura el servicio para la rama `main`.

1. Crea o selecciona una base PostgreSQL destinada a Nexus. Para una conexión interna, la base y el servicio web deben estar en la misma región.
2. En Render crea un Web Service conectado a este repositorio y selecciona `main`, o utiliza el Blueprint `render.yaml`.
3. Configura las variables del servidor según la tabla siguiente.
4. Espera a que el servicio esté disponible y comprueba la URL asignada por Render, el login y `/health/`.

| Ajuste | Valor |
| --- | --- |
| Runtime | Python 3 |
| Build command | `bash build.sh` |
| Start command | `bash start.sh` |
| Health check | `/health/` |
| Rama | `main` |

| Variable | Configuración |
| --- | --- |
| `PYTHON_VERSION` | `3.12.14` en el despliegue preparado |
| `DJANGO_SECRET_KEY` | Clave propia de al menos 50 caracteres, generada con `get_random_secret_key()` |
| `DJANGO_DEBUG` | `false` |
| `DATABASE_URL` | Conexión PostgreSQL de Nexus |
| `NEXUS_ADMIN_USERNAME` | Usuario inicial de administración |
| `NEXUS_ADMIN_PASSWORD` | Contraseña fuerte configurada como secreto del servidor |
| `WEB_CONCURRENCY` | `2` |

`build.sh` instala dependencias, prepara los archivos estáticos y verifica la configuración de producción. `start.sh` aplica migraciones, comprueba roles y cuenta inicial, y arranca Gunicorn. La cuenta inicial solo se crea si no existe; una publicación posterior conserva los usuarios y reglas existentes.

Después de crear la cuenta inicial, retira `NEXUS_ADMIN_PASSWORD` del entorno del servidor. El usuario ya creado se mantiene en la base. Los hosts y el origen CSRF de Render se obtienen de `RENDER_EXTERNAL_HOSTNAME`; un dominio propio debe añadirse a `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS`.

El plan Free de Render tiene limitaciones: los archivos locales del servicio son temporales, la aplicación puede suspenderse por inactividad y una base PostgreSQL Free expira a los 30 días. La configuración usa PostgreSQL para guardar registros y firmas. Consulta las condiciones vigentes en [Render Free](https://render.com/docs/free).

**URL desplegada:** pendiente de publicación.

## Video de demostración

**Enlace de YouTube o Loom:** pendiente de grabación y publicación.

La demostración presenta login, CRUD de empresas, selección de empresa mediante dropdown, registro y entrega de un trabajo con firma y rechazo de un dato inválido desde el back-end. También muestra la separación MVT/MVC, este repositorio y la URL desplegada.

## Interfaz y dependencias de terceros

La interfaz incluye Bootstrap 5.3.8 distribuido bajo [licencia MIT](https://github.com/twbs/bootstrap/blob/v5.3.8/LICENSE). Los archivos de `static/vendor/` conservan sus encabezados de licencia. La marca SVG es una interpretación tipográfica editable para esta web.

## Referencias oficiales

- ModelForm y ModelChoiceField: https://docs.djangoproject.com/en/5.2/topics/forms/modelforms/
- Autenticación: https://docs.djangoproject.com/en/5.2/topics/auth/default/
- Validación de modelos: https://docs.djangoproject.com/en/5.2/ref/models/instances/#validating-objects
- Restricciones: https://docs.djangoproject.com/en/5.2/ref/models/constraints/
- Despliegue: https://render.com/docs/deploy-django
