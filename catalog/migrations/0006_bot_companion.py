# Бот-помощник: подписки на разделы, напоминания о событиях, оценки после обращения, жалобы, заявки на продвижение

import django.db.models.deletion
from django.db import migrations, models


def mark_existing(apps, schema_editor):
    """Объявления, которые уже были в каталоге: подписчикам их не рассылаем,
    а просмотры до этого дня не попадают в первую недельную сводку."""
    Business = apps.get_model("catalog", "Business")
    Business.objects.update(subs_sent=True, views_week_base=models.F("views_count"))


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0005_categorygroup_kind_business_details_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="BotState",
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
                    "key",
                    models.CharField(max_length=64, unique=True, verbose_name="Ключ"),
                ),
                (
                    "value",
                    models.CharField(
                        blank=True, max_length=255, verbose_name="Значение"
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True, verbose_name="Изменено"),
                ),
            ],
            options={
                "verbose_name": "Отметка воркера",
                "verbose_name_plural": "Отметки воркера",
            },
        ),
        migrations.AddField(
            model_name="business",
            name="partner_reminded_for",
            field=models.DateField(
                blank=True,
                editable=False,
                null=True,
                verbose_name="Напомнили о конце партнёрства (для даты)",
            ),
        ),
        migrations.AddField(
            model_name="business",
            name="subs_sent",
            field=models.BooleanField(
                default=False, verbose_name="Разослано подписчикам раздела"
            ),
        ),
        migrations.AddField(
            model_name="business",
            name="views_week_base",
            field=models.PositiveIntegerField(
                default=0,
                editable=False,
                verbose_name="Просмотров на момент прошлой сводки админу",
            ),
        ),
        migrations.CreateModel(
            name="Complaint",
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
                    "reason",
                    models.CharField(
                        choices=[
                            ("spam", "Спам или обман"),
                            ("wrong", "Неверные данные"),
                            ("closed", "Больше не работает / неактуально"),
                            ("offensive", "Оскорбления"),
                            ("other", "Другое"),
                        ],
                        default="other",
                        max_length=16,
                        verbose_name="Причина",
                    ),
                ),
                (
                    "text",
                    models.CharField(
                        blank=True, max_length=500, verbose_name="Комментарий"
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("new", "Новая"),
                            ("hidden", "Скрыто"),
                            ("kept", "Оставлено"),
                        ],
                        db_index=True,
                        default="new",
                        max_length=16,
                        verbose_name="Решение",
                    ),
                ),
                (
                    "admin_notified",
                    models.BooleanField(
                        default=False, verbose_name="Отправлена админам в бот"
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(auto_now_add=True, verbose_name="Создана"),
                ),
                (
                    "decided_at",
                    models.DateTimeField(blank=True, null=True, verbose_name="Решена"),
                ),
                (
                    "business",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="complaints",
                        to="catalog.business",
                        verbose_name="Объявление",
                    ),
                ),
                (
                    "reporter",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="complaints",
                        to="catalog.telegramuser",
                        verbose_name="От кого",
                    ),
                ),
                (
                    "review",
                    models.ForeignKey(
                        blank=True,
                        help_text="Заполнено, если жалуются на отзыв, а не на объявление",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="complaints",
                        to="catalog.review",
                        verbose_name="Отзыв",
                    ),
                ),
            ],
            options={
                "verbose_name": "Жалоба",
                "verbose_name_plural": "Жалобы",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="PromoRequest",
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
                    "kind",
                    models.CharField(
                        choices=[
                            ("verified", "Знак «Проверено»"),
                            ("partner", "Партнёрство"),
                            ("ad", "Реклама"),
                        ],
                        max_length=16,
                        verbose_name="Что хочет",
                    ),
                ),
                (
                    "admin_notified",
                    models.BooleanField(
                        default=False, verbose_name="Отправлена админам в бот"
                    ),
                ),
                (
                    "is_done",
                    models.BooleanField(default=False, verbose_name="Обработана"),
                ),
                (
                    "created_at",
                    models.DateTimeField(auto_now_add=True, verbose_name="Создана"),
                ),
                (
                    "business",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="promo_requests",
                        to="catalog.business",
                        verbose_name="Объявление",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="promo_requests",
                        to="catalog.telegramuser",
                        verbose_name="Пользователь",
                    ),
                ),
            ],
            options={
                "verbose_name": "Заявка на продвижение",
                "verbose_name_plural": "Заявки на продвижение",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="Subscription",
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
                    models.DateTimeField(auto_now_add=True, verbose_name="Создана"),
                ),
                (
                    "last_sent_at",
                    models.DateTimeField(
                        blank=True,
                        editable=False,
                        null=True,
                        verbose_name="Отправлено по",
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="subscriptions",
                        to="catalog.category",
                        verbose_name="Категория",
                    ),
                ),
                (
                    "city",
                    models.ForeignKey(
                        blank=True,
                        help_text="Пусто — вся страна",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        to="catalog.city",
                        verbose_name="Город",
                    ),
                ),
                (
                    "country",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="catalog.country",
                        verbose_name="Страна",
                    ),
                ),
                (
                    "group",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="subscriptions",
                        to="catalog.categorygroup",
                        verbose_name="Надраздел",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="subscriptions",
                        to="catalog.telegramuser",
                        verbose_name="Пользователь",
                    ),
                ),
            ],
            options={
                "verbose_name": "Подписка",
                "verbose_name_plural": "Подписки",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="ContactClick",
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
                    models.DateTimeField(auto_now_add=True, verbose_name="Когда"),
                ),
                (
                    "asked_at",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="Спросили об оценке"
                    ),
                ),
                (
                    "business",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="contact_clicks",
                        to="catalog.business",
                        verbose_name="Объявление",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="contact_clicks",
                        to="catalog.telegramuser",
                        verbose_name="Пользователь",
                    ),
                ),
            ],
            options={
                "verbose_name": "Открытые контакты",
                "verbose_name_plural": "Открытые контакты",
                "ordering": ["-created_at"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("user", "business"), name="one_contact_click_per_user"
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="EventReminder",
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
                    models.DateTimeField(auto_now_add=True, verbose_name="Создано"),
                ),
                (
                    "sent_at",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="Отправлено"
                    ),
                ),
                (
                    "business",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="reminders",
                        to="catalog.business",
                        verbose_name="Событие",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="event_reminders",
                        to="catalog.telegramuser",
                        verbose_name="Пользователь",
                    ),
                ),
            ],
            options={
                "verbose_name": "Напоминание о событии",
                "verbose_name_plural": "Напоминания о событиях",
                "ordering": ["-created_at"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("user", "business"), name="one_reminder_per_event"
                    )
                ],
            },
        ),
        migrations.RunPython(mark_existing, migrations.RunPython.noop),
    ]
