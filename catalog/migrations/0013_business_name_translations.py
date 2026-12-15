from django.db import migrations, models


class Migration(migrations.Migration):
    """Название объявления на трёх языках сайта. Колонки пустые, пока воркер не переведёт название;
    до тех пор сайт показывает название так, как его написал автор."""

    dependencies = [
        ("catalog", "0012_logins"),
    ]

    operations = [
        migrations.AddField(
            model_name="business",
            name="name_uk",
            field=models.CharField(blank=True, max_length=150, verbose_name="Название (UA)"),
        ),
        migrations.AddField(
            model_name="business",
            name="name_ru",
            field=models.CharField(blank=True, max_length=150, verbose_name="Название (RU)"),
        ),
        migrations.AddField(
            model_name="business",
            name="name_en",
            field=models.CharField(blank=True, max_length=150, verbose_name="Название (EN)"),
        ),
    ]
