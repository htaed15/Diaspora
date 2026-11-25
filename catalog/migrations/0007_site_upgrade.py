# Сайт: статус «закрыто», ответ на отзыв, миниатюры фото, статистика по дням, сохранённые, поиски без результатов

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0006_bot_companion"),
    ]

    operations = [
        migrations.AddField(
            model_name="business",
            name="verified_reminded_for",
            field=models.DateField(
                blank=True,
                editable=False,
                null=True,
                verbose_name="Напомнили, что знаку «Проверено» скоро год (для даты проверки)",
            ),
        ),
        migrations.AddField(
            model_name="businessphoto",
            name="optimized",
            field=models.BooleanField(
                default=False, editable=False, verbose_name="Уменьшено"
            ),
        ),
        migrations.AddField(
            model_name="businessphoto",
            name="thumb",
            field=models.FileField(
                blank=True, upload_to="photos/%Y/%m/", verbose_name="Миниатюра"
            ),
        ),
        migrations.AddField(
            model_name="review",
            name="reply",
            field=models.TextField(blank=True, verbose_name="Ответ владельца"),
        ),
        migrations.AddField(
            model_name="review",
            name="reply_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="Когда ответил владелец"
            ),
        ),
        migrations.AddField(
            model_name="review",
            name="reply_notified",
            field=models.BooleanField(
                default=True,
                help_text="Об ответе владельца автору отзыва пишет воркер",
                verbose_name="Автору сообщили об ответе",
            ),
        ),
        migrations.AlterField(
            model_name="business",
            name="status",
            field=models.CharField(
                choices=[
                    ("pending", "На модерации"),
                    ("approved", "Опубликовано"),
                    ("rejected", "Отклонено"),
                    ("hidden", "Скрыто владельцем"),
                    ("closed", "Закрыто владельцем (вакансия занята, жильё сдано)"),
                ],
                db_index=True,
                default="pending",
                max_length=16,
                verbose_name="Статус",
            ),
        ),
        migrations.CreateModel(
            name="SearchMiss",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("query", models.CharField(max_length=64, verbose_name="Запрос")),
                (
                    "source",
                    models.CharField(
                        choices=[
                            ("site", "Поиск на сайте"),
                            ("bot", "Поиск через бота в чате"),
                        ],
                        default="site",
                        max_length=8,
                        verbose_name="Где искали",
                    ),
                ),
                (
                    "count",
                    models.PositiveIntegerField(default=1, verbose_name="Сколько раз"),
                ),
                (
                    "first_at",
                    models.DateTimeField(auto_now_add=True, verbose_name="Впервые"),
                ),
                (
                    "last_at",
                    models.DateTimeField(auto_now=True, verbose_name="Последний раз"),
                ),
                (
                    "city",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to="catalog.city",
                        verbose_name="Город",
                    ),
                ),
            ],
            options={
                "verbose_name": "Поиск без результатов",
                "verbose_name_plural": "Поиски без результатов",
                "ordering": ["-count", "-last_at"],
            },
        ),
        migrations.CreateModel(
            name="DailyStat",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("day", models.DateField(verbose_name="День")),
                (
                    "views",
                    models.PositiveIntegerField(default=0, verbose_name="Просмотры"),
                ),
                (
                    "contacts",
                    models.PositiveIntegerField(
                        default=0, verbose_name="Открыли контакты"
                    ),
                ),
                (
                    "business",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="daily_stats",
                        to="catalog.business",
                        verbose_name="Объявление",
                    ),
                ),
            ],
            options={
                "verbose_name": "Статистика за день",
                "verbose_name_plural": "Статистика по дням",
                "ordering": ["-day"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("business", "day"), name="one_stat_per_day"
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="SavedListing",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(auto_now_add=True, verbose_name="Сохранено"),
                ),
                (
                    "business",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="saved_by",
                        to="catalog.business",
                        verbose_name="Объявление",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="saved",
                        to="catalog.telegramuser",
                        verbose_name="Пользователь",
                    ),
                ),
            ],
            options={
                "verbose_name": "Сохранённое объявление",
                "verbose_name_plural": "Сохранённые объявления",
                "ordering": ["-created_at"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("user", "business"), name="save_listing_once"
                    )
                ],
            },
        ),
    ]
