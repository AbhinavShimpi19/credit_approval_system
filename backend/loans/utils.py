import math
from customers.models import Customer
from loans.models import Loan
from django.db.models import Sum, Q

# --- Financial Calculation ---

def calculate_monthly_installment(loan_amount, annual_interest_rate, tenure_months):
    """
    Calculates the EMI using the compound interest formula (flat rate for simplicity
    but adapted for monthly calculation).
    For compound interest (reducing balance), the standard EMI formula is:
    EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)
    Where P=Principal, r=Monthly Interest Rate, n=Tenure in months.
    """
    if annual_interest_rate == 0:
        return loan_amount / tenure_months

    # Monthly interest rate
    monthly_rate = (annual_interest_rate / 100) / 12
    
    # Standard EMI formula for reducing balance loan
    monthly_installment = (
        loan_amount * monthly_rate * pow(1 + monthly_rate, tenure_months) 
        / (pow(1 + monthly_rate, tenure_months) - 1)
    )
    
    return monthly_installment

# --- Credit Score and Eligibility Logic ---

def calculate_credit_score(customer_id, approved_limit):
    """
    Calculates the credit score based on historical loan data.
    The exact weightage for each component is not specified, so a simple 
    additive score is used here.
    """
    loans = Loan.objects.filter(customer_id=customer_id)
    
    # Component i: Past Loans paid on time [cite: 50]
    # Assign points based on the ratio of EMIs paid on time to total EMIs in *closed* loans
    closed_loans = loans.filter(is_active=False)
    emis_on_time_ratio = 0
    total_expected_emis = closed_loans.aggregate(Sum('tenure'))['tenure__sum'] or 1
    total_emis_paid = closed_loans.aggregate(Sum('emis_paid_on_time'))['emis_paid_on_time__sum'] or 0
    if total_expected_emis > 0:
        emis_on_time_ratio = total_emis_paid / total_expected_emis
    score_i = int(emis_on_time_ratio * 30) # Max 30 points

    # Component ii: No of loans taken in past [cite: 51]
    # Fewer loans might mean higher score, or more successfully closed loans.
    # We'll score based on the number of *closed, successful* loans.
    closed_successful_loans_count = closed_loans.count()
    score_ii = min(20, closed_successful_loans_count * 5) # Max 20 points

    # Component iii: Loan activity in current year [cite: 53]
    # Fewer recent loans might be better. Let's assume few/no recent loans = higher score.
    # (Simplified: 10 points if no active loans, 5 if 1, 0 if >1 active loan)
    active_loans_count = loans.filter(is_active=True).count()
    if active_loans_count == 0:
        score_iii = 10
    elif active_loans_count == 1:
        score_iii = 5
    else:
        score_iii = 0

    # Component iv: Loan approved volume [cite: 55]
    # Score based on how much of the approved limit has been used and repaid successfully.
    total_loan_amount = loans.aggregate(Sum('loan_amount'))['loan_amount__sum'] or 0
    volume_ratio = total_loan_amount / approved_limit if approved_limit > 0 else 0
    # Higher volume_ratio (if successfully repaid) is better. Max 20 points
    score_iv = min(20, int(volume_ratio * 10))

    initial_score = score_i + score_ii + score_iii + score_iv
    
    # Component v: If sum of current loans of customer > approved limit [cite: 57]
    current_debt = loans.filter(is_active=True).aggregate(Sum('loan_amount'))['loan_amount__sum'] or 0
    if current_debt > approved_limit:
        return 0 # Credit score = 0 [cite: 57]
        
    return initial_score

def get_corrected_interest_rate(credit_score, requested_rate):
    """
    Checks the credit score slabs and returns the corrected interest rate.
    Also returns the approval status.
    """
    approval = False
    corrected_rate = requested_rate

    if credit_score > 50:
        approval = True
        # approve loan at given rate [cite: 59]
    elif 30 < credit_score <= 50:
        if requested_rate > 12:
            approval = True
            # approve at given rate (already > 12%)
        else:
            approval = True
            corrected_rate = 12.0 # Correct the rate to lowest of slab [cite: 61, 67]
    elif 10 < credit_score <= 30:
        if requested_rate > 16:
            approval = True
            # approve at given rate (already > 16%)
        else:
            approval = True
            corrected_rate = 16.0 # Correct the rate to lowest of slab [cite: 62, 67]
    elif credit_score <= 10:
        approval = False # don't approve any loans [cite: 63]
        
    return approval, corrected_rate

def check_emi_limit(customer_id, monthly_salary, new_monthly_installment):
    """
    Checks if sum of all current EMIs > 50% of monthly salary.
    """
    # Get sum of existing active EMIs
    current_emis_sum = Loan.objects.filter(customer_id=customer_id, is_active=True)\
                        .aggregate(Sum('monthly_repayment'))['monthly_repayment__sum'] or 0
    
    total_emi = current_emis_sum + new_monthly_installment
    
    # If sum of all current EMIs > 50% of monthly salary, don't approve [cite: 64]
    if total_emi > (monthly_salary * 0.5):
        return False, "Total EMI exceeds 50% of monthly salary."
    
    return True, "Eligible based on EMI limit."