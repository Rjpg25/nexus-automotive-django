from django.urls import path
from . import core_views, views

app_name = "nexus"
urlpatterns = [
    path("core/evaluar/", core_views.evaluar, name="core_evaluar"),
    path("core/cortes/guardar/", core_views.corte_guardar, name="core_corte_guardar"),
    path("core/cortes/", core_views.cortes, name="core_cortes"),
    path("core/cortes/<int:pk>/", core_views.corte_detalle, name="core_corte_detalle"),
    path("core/beneficios/", core_views.reglas, name="core_reglas"),
    path("core/beneficios/nuevo/", core_views.regla_form, name="core_regla_crear"),
    path("core/beneficios/<int:pk>/editar/", core_views.regla_form, name="core_regla_editar"),
    path("core/beneficios/<int:pk>/eliminar/", core_views.regla_eliminar, name="core_regla_eliminar"),
    path("", views.dashboard, name="dashboard"),
    path("empresas/", views.empresas, name="empresas"),
    path("empresas/nueva/", views.empresa_form, name="empresa_crear"),
    path("empresas/<int:pk>/editar/", views.empresa_form, name="empresa_editar"),
    path("empresas/<int:pk>/eliminar/", views.empresa_eliminar, name="empresa_eliminar"),
    path("trabajos/", views.trabajos, name="trabajos"),
    path("trabajos/nuevo/", views.trabajo_form, name="trabajo_crear"),
    path("trabajos/<int:pk>/", views.trabajo_detalle, name="trabajo_detalle"),
    path("trabajos/<int:pk>/editar/", views.trabajo_form, name="trabajo_editar"),
    path("trabajos/<int:pk>/entregar/", views.trabajo_entregar, name="trabajo_entregar"),
    path("trabajos/<int:pk>/eliminar/", views.trabajo_eliminar, name="trabajo_eliminar"),
    path("reglas/", views.reglas, name="reglas"),
    path("reglas/nueva/", views.regla_form, name="regla_crear"),
    path("reglas/<int:pk>/editar/", views.regla_form, name="regla_editar"),
    path("reglas/<int:pk>/eliminar/", views.regla_eliminar, name="regla_eliminar"),
    path("core/", views.comparativo, name="comparativo"),
]
