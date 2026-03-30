from django.db import models


class LegacyPlaceholder(models.Model):
    """
    This app is kept only because it existed in the initial repo state.
    All domain models were moved to dedicated apps: users/academics/tests/results.
    """

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "core_legacy_placeholder"