from django.urls import path

from . import views

app_name = "web"

urlpatterns = [
    path("", views.home, name="home"),
    path("c/<slug:slug>/", views.category, name="category"),
    path("search/", views.search, name="search"),
    path("b/<int:pk>/", views.business, name="business"),
    path("tg/<str:kind>/<str:file_id>/", views.tg_file, name="tg_file"),
    path("go/ad/<int:pk>/", views.ad_click, name="ad_click"),
]
