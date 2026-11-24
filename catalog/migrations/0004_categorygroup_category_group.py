# Надразделы каталога: Заведения, Мастера, Услуги…

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0003_business_admin_notified_business_geocoded_address_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='CategoryGroup',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name_uk', models.CharField(max_length=120, verbose_name='Название (UA)')),
                ('name_ru', models.CharField(blank=True, max_length=120, verbose_name='Название (RU)')),
                ('name_en', models.CharField(blank=True, max_length=120, verbose_name='Название (EN)')),
                ('slug', models.SlugField(max_length=60, unique=True, verbose_name='Слаг')),
                ('emoji', models.CharField(blank=True, max_length=8, verbose_name='Эмодзи (для бота)')),
                ('order', models.PositiveSmallIntegerField(default=0, verbose_name='Порядок')),
                ('is_active', models.BooleanField(default=True, verbose_name='Активен')),
            ],
            options={
                'verbose_name': 'Надраздел',
                'verbose_name_plural': 'Надразделы',
                'ordering': ['order', 'name_uk'],
            },
        ),
        migrations.AddField(
            model_name='category',
            name='group',
            field=models.ForeignKey(blank=True, help_text='Только для разделов (у подкатегорий не заполняется)', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='sections', to='catalog.categorygroup', verbose_name='Надраздел'),
        ),
    ]
