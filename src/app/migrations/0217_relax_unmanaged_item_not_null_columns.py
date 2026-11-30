"""Let item inserts succeed when app_item has columns the model doesn't know.

A column added to app_item outside this codebase (for example a manual
ALTER TABLE or another tool sharing the database) is left out of Django's
INSERT. When that column is NOT NULL with no default, PostgreSQL fills it
with NULL and every new Item fails with a NotNullViolation. This happened
with ``watch_providers_us``. Dropping NOT NULL on those columns only is the
smallest change that unblocks inserts without touching anyone else's data.
"""

from django.db import migrations


def unmanaged_required_columns(connection, model):
    """Return app_item columns outside the model that are NOT NULL with no default."""
    if connection.vendor != "postgresql":
        return []
    known = {field.column for field in model._meta.concrete_fields}
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = %s "
            "AND is_nullable = 'NO' AND column_default IS NULL "
            "AND is_generated = 'NEVER' AND identity_generation IS NULL",
            [model._meta.db_table],
        )
        return [name for (name,) in cursor.fetchall() if name not in known]


def relax_unmanaged_columns(apps, schema_editor):
    model = apps.get_model("app", "Item")
    quote = schema_editor.quote_name
    for column in unmanaged_required_columns(schema_editor.connection, model):
        schema_editor.execute(
            f"ALTER TABLE {quote(model._meta.db_table)} "
            f"ALTER COLUMN {quote(column)} DROP NOT NULL"
        )


class Migration(migrations.Migration):
    dependencies = [
        ("app", "0216_reliable_sync_contract"),
    ]

    operations = [
        migrations.RunPython(relax_unmanaged_columns, migrations.RunPython.noop),
    ]
