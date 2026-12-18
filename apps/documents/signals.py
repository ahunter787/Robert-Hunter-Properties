"""Deleting a document row schedules its stored file for deletion after commit.

Otherwise every removed document leaves its bytes behind: a file nobody can reach,
still taking space, and still there if the row is gone for a reason (ADR-022).
"""

import logging

from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.documents.models import Document

logger = logging.getLogger("apps.documents")


def remove_stored_file(name, storage, document_id):
    """Delete one stored object, leaving a visible trail if storage refuses."""
    try:
        storage.delete(name)
    except Exception:
        logger.exception(
            "could not remove stored file for deleted document=%s; storage name=%s",
            document_id,
            name,
        )


@receiver(post_delete, sender=Document)
def delete_document_file(sender, instance, **kwargs):
    if not instance.file:
        return
    name = instance.file.name
    storage = instance.file.storage
    document_id = instance.pk
    transaction.on_commit(lambda: remove_stored_file(name, storage, document_id))
