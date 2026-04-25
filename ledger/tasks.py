from celery import shared_task
from django.db import transaction
from django.utils import timezone
from .models import Payout, LedgerEntry
import random
from datetime import timedelta

@shared_task
def process_payouts():
    payouts = Payout.objects.filter(state=Payout.PENDING)
    for payout in payouts:
        with transaction.atomic():
            payout.state = Payout.PROCESSING
            payout.save()

    processing = Payout.objects.filter(state=Payout.PROCESSING)
    for payout in processing:
        outcome = random.choices(['success', 'fail', 'hang'], [0.7, 0.2, 0.1])[0]
        if outcome == 'success':
            payout.state = Payout.COMPLETED
            payout.save()
        elif outcome == 'fail':
            payout.state = Payout.FAILED
            payout.save()
            LedgerEntry.objects.create(
                merchant=payout.merchant,
                entry_type=LedgerEntry.CREDIT,
                amount_paise=payout.amount_paise,
                payout=payout
            )
        elif outcome == 'hang':
            pass

@shared_task
def retry_stuck_payouts():
    threshold = timezone.now() - timedelta(seconds=30)
    stuck = Payout.objects.filter(
        state=Payout.PROCESSING,
        updated_at__lt=threshold,
        attempts__lt=3
    )
    for payout in stuck:
        payout.attempts += 1
        payout.save()
        process_payouts.delay()

    failed = Payout.objects.filter(
        state=Payout.PROCESSING,
        attempts__gte=3
    )
    for payout in failed:
        with transaction.atomic():
            payout.state = Payout.FAILED
            payout.save()
            LedgerEntry.objects.create(
                merchant=payout.merchant,
                entry_type=LedgerEntry.CREDIT,
                amount_paise=payout.amount_paise,
                payout=payout
            )