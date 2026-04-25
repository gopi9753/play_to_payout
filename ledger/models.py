from django.db import models

class Merchant(models.Model):
    name = models.CharField(max_length=255)

class BankAccount(models.Model):
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE)
    account_number = models.CharField(max_length=32)
    ifsc = models.CharField(max_length=16)

class LedgerEntry(models.Model):
    CREDIT = 'credit'
    DEBIT = 'debit'
    ENTRY_TYPE_CHOICES = [(CREDIT, 'Credit'), (DEBIT, 'Debit')]
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE)
    entry_type = models.CharField(max_length=6, choices=ENTRY_TYPE_CHOICES)
    amount_paise = models.BigIntegerField()
    payout = models.ForeignKey('Payout', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

class Payout(models.Model):
    PENDING = 'pending'
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'
    STATE_CHOICES = [
        (PENDING, 'Pending'),
        (PROCESSING, 'Processing'),
        (COMPLETED, 'Completed'),
        (FAILED, 'Failed'),
    ]
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE)
    bank_account = models.ForeignKey(BankAccount, on_delete=models.PROTECT)
    amount_paise = models.BigIntegerField()
    state = models.CharField(max_length=10, choices=STATE_CHOICES, default=PENDING)
    attempts = models.IntegerField(default=0)
    held = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class IdempotencyKey(models.Model):
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE)
    key = models.CharField(max_length=36)
    payout = models.OneToOneField(Payout, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)