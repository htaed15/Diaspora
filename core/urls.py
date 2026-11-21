from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = f"{settings.PROJECT_NAME} — админка"
admin.site.site_title = settings.PROJECT_NAME
admin.site.index_title = "Управление каталогом"

urlpatterns = [
    path(settings.ADMIN_PATH, admin.site.urls),
    path("", include("web.urls")),
]

if settings.DEBUG:  # на сервере /media/ раздаёт Caddy
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "web.views.not_found"
