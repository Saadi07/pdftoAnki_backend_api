import stripe

from config.configuration import STRIPE_API_KEY , MONTHLY_PLAN_ID ,YEARLY_PLAN_ID , LIFETIME_PLAN_ID, NEW_MONTHLY_PLAN_ID, NEW_QUARTERLY_PLAN_ID, NEW_YEARLY_PLAN_ID

stripe.api_key = STRIPE_API_KEY


def check_stripe_customer_details(customer_email:str="abc@gmail.com"):
    #customer_email = customer_email.lower()
    customers = stripe.Customer.list(email=customer_email, limit=1)
    customer = (customers.data)
    response_object = {}
    if len(customer)==0:
        response_object["is_customer"] = False
        response_object["customer_object"] = None
        response_object["customer_id"] = None
        return response_object
    else:
        response_object["is_customer"] = True
        response_object["customer_object"] = customer[0]
        response_object["customer_id"] = customer[0]["id"]
        return response_object
    

def check_subscription_status(customer_id:str):

    subscriptions = stripe.Subscription.list(customer=customer_id, status="active")
    return bool(subscriptions.data)
    

def get_subscription_by_customer(customer_id:str):
    subscriptions = stripe.Subscription.list(customer=customer_id, status="active")
    return subscriptions

def get_plan_details_by_customer(customer_id:str):
    subscriptions = stripe.Subscription.list(customer=customer_id, status="active")
    return subscriptions.data[0]['items']['data'][0]['plan']

def create_checkout_session(customer_email:str , plan_id:str):
    if plan_id in [MONTHLY_PLAN_ID, YEARLY_PLAN_ID, NEW_YEARLY_PLAN_ID, NEW_QUARTERLY_PLAN_ID, NEW_MONTHLY_PLAN_ID]:
        # Create a recurring subscription
        checkout_session =  stripe.checkout.Session.create(
            customer_email=customer_email,
            line_items=[{
                "price": plan_id,
                "quantity": 1,
            }],
            metadata={"plan_id":plan_id},
            allow_promotion_codes=True, 
            mode="subscription",
            success_url="https://new.pdf2-anki.com/payment-successful",
            cancel_url="https://new.pdf2-anki.com/power-user"
        )
       
        return checkout_session

    elif plan_id == LIFETIME_PLAN_ID:
        # Create a one-time payment
        checkout_session =  stripe.checkout.Session.create(
            customer_email=customer_email,
            line_items=[{
                "price": plan_id,
                "quantity": 1,
            }],
            metadata={"plan_id":plan_id},
            customer_creation="always",
            allow_promotion_codes=True, 
            mode="payment",
            success_url=f"https://new.pdf2-anki.com/payment-successful",
            cancel_url="https://new.pdf2-anki.com/power-user"
        )
       
        return checkout_session
    else:
        raise ValueError("Invalid plan ID")   
    

def check_payment_intent(customer_id, amount=1599):

    try:

        payment_intent = stripe.PaymentIntent.list(customer=customer_id, limit= 1)

        if (payment_intent["data"][0]['status']== "succeeded"):

            payment_amount = payment_intent['data'][0]['amount']/100

            if (payment_amount == amount):
                return True
            else:
                return False

        return False
    
    except:

        return False

def check_checkout_session(customer_id):
    try:
       checkout_session =  stripe.checkout.Session.list(limit=1,customer=customer_id)
       if(checkout_session['data'][0]['metadata']["plan_id"] == LIFETIME_PLAN_ID and checkout_session['data'][0]['payment_status'] == 'paid'):
           return True
       return False
    except:
        return False