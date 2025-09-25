import math
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Customer
from .serializers import RegisterRequestSerializer, RegisterResponseSerializer

class RegisterCustomerView(APIView):
    """
    API endpoint for adding a new customer. /register
    """
    def post(self, request):
        serializer = RegisterRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        monthly_salary = data['monthly_income'] # monthly_income from request maps to monthly_salary in model [cite: 43]
        
        # Calculate approved_limit = 36 * monthly_salary (rounded to nearest lakh) [cite: 39, 41]
        approved_limit = monthly_salary * 36
        # Round to nearest lakh (100000)
        approved_limit = int(round(approved_limit / 100000) * 100000)
        
        try:
            # Create the customer instance
            customer = Customer.objects.create(
                first_name=data['first_name'],
                last_name=data['last_name'],
                phone_number=data['phone_number'],
                age=data['age'],
                monthly_salary=monthly_salary,
                approved_limit=approved_limit,
                current_debt=0 # New customers start with 0 debt
            )
        except Exception as e:
            # Handle potential database error (e.g., duplicate phone number if unique constraint is used)
            return Response({"error": "Failed to create customer."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        response_serializer = RegisterResponseSerializer(customer)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)