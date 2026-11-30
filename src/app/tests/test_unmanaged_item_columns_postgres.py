from importlib import import_module
from unittest import skipUnless

from django.db import connection
from django.test import TransactionTestCase

from app.models import Item

migration = import_module("app.migrations.0217_relax_unmanaged_item_not_null_columns")


@skipUnless(connection.vendor == "postgresql", "column drift is PostgreSQL-only")
class UnmanagedItemColumnTests(TransactionTestCase):
    """A NOT NULL column the model doesn't know must not block new items."""

    def setUp(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "ALTER TABLE app_item ADD COLUMN watch_providers_us jsonb NOT NULL"
            )

    def tearDown(self):
        with connection.cursor() as cursor:
            cursor.execute("ALTER TABLE app_item DROP COLUMN watch_providers_us")

    def test_relax_lets_item_create_succeed(self):
        self.assertEqual(
            migration.unmanaged_required_columns(connection, Item),
            ["watch_providers_us"],
        )

        with connection.schema_editor() as schema_editor:
            migration.relax_unmanaged_columns(
                type("Apps", (), {"get_model": staticmethod(lambda *_: Item)}),
                schema_editor,
            )

        self.assertEqual(migration.unmanaged_required_columns(connection, Item), [])
        item = Item.objects.create(
            media_id="1800491",
            source="tmdb",
            media_type="movie",
            title="Secrets in a Small Georgia Town",
        )
        self.assertTrue(Item.objects.filter(pk=item.pk).exists())
