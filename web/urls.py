from django.urls import path

from . import views, views_account

app_name = "web"

urlpatterns = [
    path("", views.home, name="home"),
    path("g/<slug:slug>/", views.group, name="group"),
    path("c/<slug:slug>/", views.category, name="category"),
    path("search/", views.search, name="search"),
    path("map/", views.map_view, name="map"),
    path("b/<int:pk>/", views.business, name="business"),
    path("b/<int:pk>/review/", views_account.review_submit, name="review"),
    path("b/<int:pk>/contact/", views_account.contact_ping, name="contact_ping"),
    path("b/<int:pk>/complain/", views_account.complain, name="complain"),
    path("app/", views_account.app_view, name="app"),
    path("app/login/", views_account.app_login, name="app_login"),
    path("login/", views_account.login_view, name="login"),
    path("login/check/", views_account.login_check, name="login_check"),
    path("logout/", views_account.logout_view, name="logout"),
    path("my/", views_account.cabinet, name="cabinet"),
    path("my/new/", views_account.business_form, name="business_new"),
    path("my/geocode/", views_account.geocode_view, name="geocode"),
    path("my/<int:pk>/edit/", views_account.business_form, name="business_edit"),
    path("my/<int:pk>/renew/", views_account.business_renew, name="business_renew"),
    path("my/<int:pk>/visibility/", views_account.business_visibility, name="business_visibility"),
    path("my/<int:pk>/promo/", views_account.promo_request, name="promo_request"),
    path("about/", views.page, {"name": "about"}, name="about"),
    path("for-business/", views.page, {"name": "for-business"}, name="for_business"),
    path("privacy/", views.page, {"name": "privacy"}, name="privacy"),
    path("tg/<str:kind>/<str:file_id>/", views.tg_file, name="tg_file"),
    path("go/ad/<int:pk>/", views.ad_click, name="ad_click"),
    path("robots.txt", views.robots_txt, name="robots"),
    path("sitemap.xml", views.sitemap_xml, name="sitemap"),
]
