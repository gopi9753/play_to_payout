import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'play_to_payout.settings')
django.setup()

from ledger.models import Merchant, BankAccount, LedgerEntry

def run():
    m1 = Merchant.objects.create(name="Alice Agency")
    m2 = Merchant.objects.create(name="Bob Freelancer")
    b1 = BankAccount.objects.create(merchant=m1, account_number="111", ifsc="IFSC1")
    b2 = BankAccount.objects.create(merchant=m2, account_number="222", ifsc="IFSC2")
    LedgerEntry.objects.create(merchant=m1, entry_type='credit', amount_paise=100000)
    LedgerEntry.objects.create(merchant=m2, entry_type='credit', amount_paise=50000)

if __name__ == '__main__':
    run()