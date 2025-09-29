def calculate_credit_score(customer, requested_amount):
    loans = customer.loans.all()
    score = 50  # baseline
    
    # If current loans exceed approved limit → score = 0
    if sum(l.loan_amount for l in loans if l.is_active) + requested_amount > customer.approved_limit:
        return 0

    # Past repayment history
    on_time_payments = sum(l.EMIs_paid_on_time for l in loans)
    score += min(20, on_time_payments)

    # Loan activity in current year
    score += len([l for l in loans if l.start_date.year == 2024]) * 5

    # Loan volume
    score += sum(l.loan_amount for l in loans) / 100000  # scaled

    return min(100, score)

def calculate_emi(principal, rate, tenure):
    r = rate / 12 / 100
    return (principal * r * (1 + r) ** tenure) / ((1 + r) ** tenure - 1)