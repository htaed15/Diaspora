# Типы анкет: вакансии, события, жильё, туристические места

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0004_categorygroup_category_group'),
    ]

    operations = [
        migrations.AddField(
            model_name='categorygroup',
            name='kind',
            field=models.CharField(choices=[('business', 'Заведение или услуга'), ('job', 'Вакансия'), ('event', 'Событие'), ('housing', 'Жильё'), ('place', 'Туристическое место')], default='business', max_length=16, verbose_name='Тип анкеты'),
        ),
        migrations.AddField(
            model_name='business',
            name='details',
            field=models.JSONField(blank=True, default=dict, verbose_name='Поля анкеты'),
        ),
        migrations.AddField(
            model_name='business',
            name='starts_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Начало события'),
        ),
        migrations.AddField(
            model_name='business',
            name='expires_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Показывать до'),
        ),
        migrations.AddField(
            model_name='business',
            name='expiry_notified',
            field=models.BooleanField(default=False, verbose_name='Владелец предупреждён, что срок показа кончается'),
        ),
    ]
