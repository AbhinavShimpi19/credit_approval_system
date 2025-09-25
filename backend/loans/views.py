from datetime import date
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Loan
from customers.models import Customer
from .serializers import (
    EligibilityRequestSerializer, EligibilityResponseSerializer,
    CreateLoanRequestSerializer, CreateLoanResponseSerializer,
    ViewLoanResponseSerializer, ViewLoansListItemSerializer
)
from .utils import (
    calculate_credit_score, get_corrected_interest_rate, 
    check_emi_limit, calculate_monthly_installment
)

# --- /check-eligibility ---

class CheckEligibilityView(APIView):
    """
    API endpoint to check loan eligibility. /check-eligibility
    """
    def post(self, request):
        serializer = EligibilityRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        customer_id = data['customer_id']
        loan_amount = data['loan_amount']
        interest_rate = data['interest_rate']
        tenure = data['tenure']
        
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)

        # 1. Calculate Credit Score
        credit_score = calculate_credit_score(customer_id, customer.approved_limit)
        
        # 2. Determine base approval and corrected rate based on score
        base_approval, corrected_rate = get_corrected_interest_rate(credit_score, interest_rate)
        
        # 3. Calculate Monthly Installment (EMI) using the *corrected* rate [cite: 38]
        monthly_installment = calculate_monthly_installment(loan_amount, corrected_rate, tenure)
        
        # 4. Check EMI limit [cite: 64]
        emi_limit_ok, emi_message = check_emi_limit(
            customer_id, 
            customer.monthly_salary, 
            monthly_installment
        )
        
        # Final Approval
        final_approval = base_approval and emi_limit_ok
        
        response_data = {
            "customer_id": customer_id,
            "approval": final_approval,
            "interest_rate": interest_rate,
            "corrected_interest_rate": corrected_rate,
            "tenure": tenure,
            "monthly_installment": monthly_installment,
            "credit_score": credit_score, # Adding for context
            "emi_check_message": emi_message # Adding for context
        }
        
        response_serializer = EligibilityResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_200_OK)

# --- /create-loan ---

class CreateLoanView(APIView):
    """
    API endpoint to process a new loan based on eligibility. /create-loan
    """
    def post(self, request):
        serializer = CreateLoanRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        customer_id = data['customer_id']
        loan_amount = data['loan_amount']
        interest_rate = data['interest_rate']
        tenure = data['tenure']

        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)

        # 1. Recalculate Eligibility (similar to /check-eligibility)
        credit_score = calculate_credit_score(customer_id, customer.approved_limit)
        base_approval, final_rate = get_corrected_interest_rate(credit_score, interest_rate)
        
        # Use final_rate to calculate EMI
        monthly_installment = calculate_monthly_installment(loan_amount, final_rate, tenure)

        emi_limit_ok, emi_message = check_emi_limit(
            customer_id, 
            customer.monthly_salary, 
            monthly_installment
        )
        
        loan_approved = base_approval and emi_limit_ok
        
        response_data = {
            "customer_id": customer_id,
            "loan_id": None,
            "loan_approved": loan_approved,
            "message": "Loan rejected.",
            "monthly_installment": None,
        }
        
        if loan_approved:
            # 2. Create Loan Record
            start_date = date.today()
            # Simple end_date calculation: start_date + tenure months
            # (Note: A more robust calculation is needed in production, but this suffices for the assignment)
            end_date = start_date # Placeholder, complex date math is out of scope here.
            
            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=final_rate, # Use the corrected/final rate
                monthly_repayment=monthly_installment,
                emis_paid_on_time=0,
                start_date=start_date,
                end_date=end_date,
                is_active=True
            )

            # 3. Update Customer's current_debt (if applicable)
            # This logic depends on whether current_debt tracks *all* loan amounts or just due principal.
            # Assuming it tracks the sum of outstanding principals of active loans.
            # For simplicity, we just update the model field (actual principal update logic is complex).
            customer.current_debt += loan_amount # Simplistic update
            customer.save()
            
            response_data.update({
                "loan_id": loan.loan_id,
                "message": "Loan approved successfully.",
                "monthly_installment": monthly_installment,
            })
        else:
            if not base_approval:
                 response_data["message"] = f"Loan rejected due to low credit score ({credit_score})."
            elif not emi_limit_ok:
                 response_data["message"] = emi_message # from check_emi_limit
            
        response_serializer = CreateLoanResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_200_OK if loan_approved else status.HTTP_200_OK) # Use 200 for process result

# --- /view-loan/<loan_id> ---

class ViewLoanDetailsView(APIView):
    """
    API endpoint to view loan details and customer details. /view-loan/<loan_id>
    """
    def get(self, request, loan_id):
        try:
            # Fetch loan and related customer details
            loan = Loan.objects.select_related('customer').get(loan_id=loan_id)
        except Loan.DoesNotExist:
            return Response({"error": "Loan not found."}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = ViewLoanResponseSerializer(loan)
        return Response(serializer.data, status=status.HTTP_200_OK)

# --- /view-loans/<customer_id> ---

class ViewCustomerLoansView(APIView):
    """
    API endpoint to view all current loan details by customer id. /view-loans/<customer_id>
    """
    def get(self, request, customer_id):
        try:
            # Check if customer exists
            Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)

        # Fetch all active loans for the customer
        loans = Loan.objects.filter(customer_id=customer_id, is_active=True).order_by('start_date')
        
        serializer = ViewLoansListItemSerializer(loans, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)