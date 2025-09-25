from rest_framework import serializers
from .models import Loan
from customers.models import Customer
from customers.serializers import RegisterResponseSerializer


# --- /check-eligibility ---
class EligibilityRequestSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    loan_amount = serializers.FloatField()
    interest_rate = serializers.FloatField()
    tenure = serializers.IntegerField()


class EligibilityResponseSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    approval = serializers.BooleanField()
    interest_rate = serializers.FloatField()
    corrected_interest_rate = serializers.FloatField()
    tenure = serializers.IntegerField()
    monthly_installment = serializers.FloatField()


# --- /create-loan ---
class CreateLoanRequestSerializer(EligibilityRequestSerializer):
    pass  # Uses the same fields as eligibility check


class CreateLoanResponseSerializer(serializers.Serializer):
    loan_id = serializers.IntegerField(allow_null=True)
    customer_id = serializers.IntegerField()
    loan_approved = serializers.BooleanField()
    message = serializers.CharField()
    monthly_installment = serializers.FloatField(allow_null=True)


# --- /view-loan/loan_id ---
class CustomerLoanDetailSerializer(RegisterResponseSerializer):
    """Nested customer details for /view-loan."""
    class Meta:
        model = Customer
        fields = ('customer_id', 'first_name', 'last_name', 'phone_number', 'age')


class ViewLoanResponseSerializer(serializers.ModelSerializer):
    customer = CustomerLoanDetailSerializer(read_only=True)

    class Meta:
        model = Loan
        fields = (
            'loan_id', 'customer', 'loan_amount', 'interest_rate',
            'monthly_installment', 'tenure'
        )


# --- /view-loans/customer_id ---
class ViewLoansListItemSerializer(serializers.ModelSerializer):
    repayments_left = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = (
            'loan_id', 'loan_amount', 'interest_rate',
            'monthly_installment', 'repayments_left'
        )

    def get_repayments_left(self, obj):
        from datetime import date
        if obj.start_date:
            months_passed = (date.today().year - obj.start_date.year) * 12 + (date.today().month - obj.start_date.month)
            return max(0, obj.tenure - months_passed)
        return max(0, obj.tenure - obj.emis_paid_on_time)
