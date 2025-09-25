from django.db import models

class Customer(models.Model):
    # Data from 'customer_data.xlsx'
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15, unique=True)
    monthly_salary = models.IntegerField() # 'monthly_salary' from file [cite: 20]
    approved_limit = models.IntegerField() # 'approved_limit' from file [cite: 21]
    current_debt = models.IntegerField(default=0) # 'current_debt' from file [cite: 22]

    # Additional fields from /register
    age = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.customer_id})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"