from fastapi import  APIRouter ,Depends ,Request , HTTPException 
from services.payment_service import check_stripe_customer_details , check_subscription_status , get_subscription_by_customer , create_checkout_session , get_plan_details_by_customer
from pydantic_models.user_models import User_Email
from pydantic_models.payment_models import Customer_ID , Checkout_Session
from middleware.auth import authentication
from config.logger import logger


payment_router = APIRouter(
    prefix="/api/payment",
    tags=["payment"],
    responses={404: {"description": "Not found"}},
)


@payment_router.post("/check_stripe_customer_details")
def check_stripe_customer_details_controller(user:User_Email , user_info:str=Depends(authentication)):
    try:
        subscription_status = check_stripe_customer_details(user.email)
        return {"data":subscription_status}
    except Exception as e:
        # logger.error(f"Error at checking user subscription : {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")


@payment_router.get("/plan_details")
def get_plan_id_by_customer_controller(customer_id:str , user_info:str=Depends(authentication)):
    try:
        plan_details = get_plan_details_by_customer(customer_id)
        return {"data":plan_details}
    except Exception as e:
        # logger.error(f"Error at getting plan details : {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")

@payment_router.post("/check_subscription")
def check_subscription_controller(customer:Customer_ID , user_info:str=Depends(authentication)):
    try:
        subscription_status = check_subscription_status(customer.customer_id)
        return {"data":subscription_status}
    except Exception as e:
        # logger.error(f"Error at check_subscription : {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")

@payment_router.get("/get_subscription_details")
def check_subscription_controller(customer_id:str , user_info:str=Depends(authentication)):
    try:
        subscription_details= get_subscription_by_customer(customer_id)
        return {"data" : subscription_details}
    except Exception as e:
        # logger.error(f"Error at check_subscription : {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")


@payment_router.post("/create_checkout_session")
def create_checkout_session_controller(customer_info:Checkout_Session , user_info:str=Depends(authentication)):
    try:
        checkout_session  = create_checkout_session(customer_info.customer_email ,customer_info.plan_id)
        return {"data":checkout_session}
    except Exception as e:
        # logger.error(f"Error at creating checkout session : {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")


