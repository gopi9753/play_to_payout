from django.db import transaction
from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Merchant, BankAccount, Payout, LedgerEntry, IdempotencyKey
from .serializers import PayoutSerializer, BankAccountSerializer

def get_balances(merchant_id):
    credits = LedgerEntry.objects.filter(
        merchant_id=merchant_id, entry_type=LedgerEntry.CREDIT
    ).aggregate(total=Sum('amount_paise'))['total'] or 0
    debits = LedgerEntry.objects.filter(
        merchant_id=merchant_id, entry_type=LedgerEntry.DEBIT
    ).aggregate(total=Sum('amount_paise'))['total'] or 0
    held = Payout.objects.filter(
        merchant_id=merchant_id, state=Payout.PENDING
    ).aggregate(total=Sum('amount_paise'))['total'] or 0
    available = credits - debits - (held or 0)
    return {'available': available, 'held': held or 0}

class DashboardView(APIView):
    def get(self, request):
        merchant = Merchant.objects.first()  # For demo, pick first merchant
        balances = get_balances(merchant.id)
        credits = LedgerEntry.objects.filter(merchant=merchant, entry_type='credit').order_by('-created_at')[:5]
        debits = LedgerEntry.objects.filter(merchant=merchant, entry_type='debit').order_by('-created_at')[:5]
        payouts = Payout.objects.filter(merchant=merchant).order_by('-created_at')[:10]
        return Response({
            'merchant': merchant.name,
            'available_balance': balances['available'],
            'held_balance': balances['held'],
            'recent_credits': [{'amount_paise': c.amount_paise, 'created_at': c.created_at} for c in credits],
            'recent_debits': [{'amount_paise': d.amount_paise, 'created_at': d.created_at} for d in debits],
            'payouts': PayoutSerializer(payouts, many=True).data,
            'bank_accounts': BankAccountSerializer(BankAccount.objects.filter(merchant=merchant), many=True).data
        })

class PayoutRequestView(APIView):
    def post(self, request):
        merchant = Merchant.objects.first()  # For demo, pick first merchant
        idempotency_key = request.headers.get('Idempotency-Key')
        amount_paise = int(request.data['amount_paise'])
        bank_account_id = request.data['bank_account_id']

        if not idempotency_key:
            return Response({'error': 'Idempotency-Key required'}, status=400)

        try:
            with transaction.atomic():
                existing = IdempotencyKey.objects.select_for_update().filter(
                    merchant=merchant, key=idempotency_key
                ).first()
                if existing:
                    payout = existing.payout
                    return Response({'payout_id': payout.id, 'state': payout.state, 'amount_paise': payout.amount_paise})

                credits = LedgerEntry.objects.filter(
                    merchant=merchant, entry_type=LedgerEntry.CREDIT
                ).aggregate(total=Sum('amount_paise'))['total'] or 0
                debits = LedgerEntry.objects.filter(
                    merchant=merchant, entry_type=LedgerEntry.DEBIT
                ).aggregate(total=Sum('amount_paise'))['total'] or 0
                held = Payout.objects.select_for_update().filter(
                    merchant=merchant, state=Payout.PENDING
                ).aggregate(total=Sum('amount_paise'))['total'] or 0
                available = credits - debits - (held or 0)
                if amount_paise > available:
                    return Response({'error': 'Insufficient balance'}, status=400)

                bank_account = BankAccount.objects.get(id=bank_account_id, merchant=merchant)
                payout = Payout.objects.create(
                    merchant=merchant,
                    bank_account=bank_account,
                    amount_paise=amount_paise,
                    state=Payout.PENDING,
                    held=True
                )
                LedgerEntry.objects.create(
                    merchant=merchant,
                    entry_type=LedgerEntry.DEBIT,
                    amount_paise=amount_paise,
                    payout=payout
                )
                IdempotencyKey.objects.create(
                    merchant=merchant, key=idempotency_key, payout=payout
                )
                return Response({'payout_id': payout.id, 'state': payout.state, 'amount_paise': payout.amount_paise})
        except Exception as e:
            return Response({'error': str(e)}, status=500)