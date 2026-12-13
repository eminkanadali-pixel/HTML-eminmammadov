# -*- coding: utf-8 -*-
from celery import shared_task


@shared_task
def ping():
    """Celery worker-in işlədiyini yoxlamaq üçün sadə task."""
    return "pong"
