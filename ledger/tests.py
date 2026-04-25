from django.test import TestCase
from .models import Merchant, BankAccount, LedgerEntry
from django.urls import reverse
from threading import Thread

class ConcurrencyTest(TestCase):
    def setUp(self):
        self.merchant = Merchant.objects.create(name="Test")
        self.bank = BankAccount.objects.create(merchant=self.merchant, account_number="123", ifsc="IFSC")
        LedgerEntry.objects.create(merchant=self.merchant, entry_type='credit', amount_paise=10000)

    def payout_request(self, responses, idx):
        resp = self.client.post(
            reverse('payout-request'),
            {'amount_paise': 6000, 'bank_account_id': self.bank.id},
            HTTP_IDEMPOTENCY_KEY=f"test-key-{idx}"
        )
        responses.append(resp)

    def test_concurrent_payouts(self):
        responses = []
        threads = [Thread(target=self.payout_request, args=(responses, i)) for i in range(2)]
        for t in threads: t.start()
        for t in threads: t.join()
        success = [r for r in responses if r.status_code == 200]
        fail = [r for r in responses if r.status_code == 400]
        self.assertEqual(len(success), 1)
        self.assertEqual(len(fail), 1)

class IdempotencyTest(TestCase):
    def setUp(self):
        self.merchant = Merchant.objects.create(name="Test")
        self.bank = BankAccount.objects.create(merchant=self.merchant, account_number="123", ifsc="IFSC")
        LedgerEntry.objects.create(merchant=self.merchant, entry_type='credit', amount_paise=10000)

    def test_idempotency(self):
        key = "same-key"
        resp1 = self.client.post(
            reverse('payout-request'),
            {'amount_paise': 5000, 'bank_account_id': self.bank.id},
            HTTP_IDEMPOTENCY_KEY=key
        )
        resp2 = self.client.post(
            reverse('payout-request'),
            {'amount_paise': 5000, 'bank_account_id': self.bank.id},
            HTTP_IDEMPOTENCY_KEY=key
        )
        self.assertEqual(resp1.json(), resp2.json())