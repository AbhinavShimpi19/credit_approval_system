from django.db import models
from customers.models import Customer

class Loan(models.Model):
    # Data from 'loan_data.xlsx'
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE) # customer id [cite: 26]
    loan_amount = models.FloatField() # loan amount [cite: 28]
    tenure = models.IntegerField() # tenure [cite: 29]
    interest_rate = models.FloatField() # interest rate [cite: 30]
    monthly_repayment = models.FloatField() # monthly repayment (emi) [cite: 31]
    emis_paid_on_time = models.IntegerField() # EMIs paid on time [cite: 32]
    start_date = models.DateField() # start date [cite: 33]
    end_date = models.DateField() # end date [cite: 34]

    # Fields for new loans (may be null initially for imported data)
    monthly_installment = models.FloatField(null=True, blank=True)
    
    # Status can be useful for tracking
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Loan {self.loan_id} for Customer {self.customer.customer_id}"