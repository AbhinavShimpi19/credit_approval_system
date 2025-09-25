from rest_framework import serializers
from .models import Customer

class RegisterRequestSerializer(serializers.Serializer):
    """Serializer for the /register request body."""
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    age = serializers.IntegerField()
    monthly_income = serializers.IntegerField()  # maps to monthly_salary in model
    phone_number = serializers.CharField(max_length=15)


class RegisterResponseSerializer(serializers.ModelSerializer):
    """Serializer for the /register response body."""
    name = serializers.CharField(source='full_name', read_only=True)
    monthly_income = serializers.IntegerField(source='monthly_salary', read_only=True)
    age = serializers.IntegerField(read_only=True)

    class Meta:
        model = Customer
        fields = (
            'customer_id',
            'name',
            'age',
            'monthly_income',
            'approved_limit',
            'phone_number',
        )
