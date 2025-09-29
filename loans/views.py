from rest_framework.response import Response
from rest_framework.decorators import api_view
from .models import Customer, Loan
from .serializers import CustomerSerializer, LoanSerializer
from .utils import calculate_credit_score, calculate_emi

@api_view(['POST'])
def register(request):
    data = request.data
    approved_limit = round(36 * float(data["monthly_income"]), -5)  # nearest lakh
    customer = Customer.objects.create(
        first_name=data["first_name"],
        last_name=data["last_name"],
        age=data["age"],
        monthly_income=data["monthly_income"],
        phone_number=data["phone_number"],
        approved_limit=approved_limit,
    )
    return Response(CustomerSerializer(customer).data)

@api_view(['POST'])
def check_eligibility(request):
    data = request.data
    customer = Customer.objects.get(customer_id=data["customer_id"])
    
    score = calculate_credit_score(customer, data["loan_amount"])
    tenure = int(data["tenure"])
    requested_rate = float(data["interest_rate"])
    
    if score <= 10:
        return Response({"customer_id": customer.customer_id, "approval": False})

    corrected_rate = requested_rate
    if score > 50:
        min_rate = 10
    elif score > 30:
        min_rate = 12
    elif score > 10:
        min_rate = 16
    else:
        min_rate = 20
        
    if requested_rate < min_rate:
        corrected_rate = min_rate

    # EMI check
    emi = calculate_emi(data["loan_amount"], corrected_rate, tenure)
    if emi > 0.5 * customer.monthly_income:
        return Response({"customer_id": customer.customer_id, "approval": False})

    return Response({
        "customer_id": customer.customer_id,
        "approval": True,
        "interest_rate": requested_rate,
        "corrected_interest_rate": corrected_rate,
        "tenure": tenure,
        "monthly_installment": emi
    })

@api_view(['POST'])
def create_loan(request):
    data = request.data
    try:
        customer = Customer.objects.get(customer_id=data["customer_id"])
    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=404)

    loan_amount = float(data["loan_amount"])
    interest_rate = float(data["interest_rate"])
    tenure = int(data["tenure"])

    # Calculate EMI
    from .utils import calculate_emi
    emi = calculate_emi(loan_amount, interest_rate, tenure)

    # Check if EMI is affordable
    if emi > 0.5 * customer.monthly_income:
        return Response({
            "loan_id": None,
            "customer_id": customer.customer_id,
            "loan_approved": False,
            "message": "EMIs exceed 50% of monthly income",
            "monthly_installment": emi
        })

    # Create loan
    loan = Loan.objects.create(
        customer=customer,
        loan_amount=loan_amount,
        interest_rate=interest_rate,
        tenure=tenure,
        monthly_installment=emi,
        is_active=True
    )

    return Response({
        "loan_id": loan.loan_id,
        "customer_id": loan.customer.customer_id,
        "loan_approved": True,
        "message": "Loan approved successfully",
        "monthly_installment": loan.monthly_installment,
    })

@api_view(['GET'])
def view_loans_by_customer(request, customer_id):
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=404)

    loans = customer.loans.all()
    loans_list = []
    for l in loans:
        repayments_left = l.tenure - l.EMIs_paid_on_time
        loans_list.append({
            "loan_id": l.loan_id,
            "loan_amount": l.loan_amount,
            "interest_rate": l.interest_rate,
            "monthly_installment": l.monthly_installment,
            "repayments_left": repayments_left
        })

    return Response(loans_list)

@api_view(['GET'])
def view_loan(request, loan_id):
    try:
        loan = Loan.objects.get(loan_id=loan_id)
    except Loan.DoesNotExist:
        return Response({"error": "Loan not found"}, status=404)

    loan_data = {
        "loan_id": loan.loan_id,
        "customer": {
            "id": loan.customer.customer_id,
            "name": f"{loan.customer.first_name} {loan.customer.last_name}",
            "phone": loan.customer.phone_number,
            "age": loan.customer.age
        },
        "loan_amount": loan.loan_amount,
        "interest_rate": loan.interest_rate,
        "monthly_installment": loan.monthly_installment,
        "tenure": loan.tenure
    }
    return Response(loan_data)