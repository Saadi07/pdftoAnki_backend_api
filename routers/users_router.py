from fastapi import APIRouter , HTTPException, Depends
from fastapi.responses import JSONResponse
from services.users_service import google_login_service , create_user_service, signup, login, get_flash_card_count_service , get_users_information, email_exists, create_reset_token, token_exists, update_password,  send_reset_token_email, verify_email_service
from pydantic_models.user_models import Google_Token , User, Google_Test,  User_Email, Password_Reset
from middleware.auth import authentication
from config.logger import logger

user_router = APIRouter(
    prefix="/api/users",
    tags=["users"],
    responses={404: {"description": "Not found"}},
)


@user_router.post("/google_login")
def login_controller(google_token:Google_Token):
    try:
        token = google_login_service(google_token.google_token)
        return token
    except Exception as e:
       logger.error(f"Error at login  : {e}")
       raise HTTPException(status_code=500, detail=f"Error:{e}")
    

@user_router.post("/create_user")
def create_user_controller(user:Google_Test):
    try:
        response = create_user_service(user.email)
        return response
    except Exception as e:
        logger.error(f"Error at create uers :  {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")

@user_router.post("/login")
def create_user_controller(user:User):
    try:
        response = login(user.email, user.password)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error:{e}")

@user_router.post("/signup")
def create_user_controller(user:User):
    try:
        response = signup(user.email, user.username, user.password)
        return response
    except Exception as e:
        logger.error(f"Error at create uers :  {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")
    
@user_router.get("/get_flash_card_count")
def get_flash_card_count_controller(user_info=Depends(authentication)):
    try:
        response = get_flash_card_count_service(user_info['email'])
        return response
    except Exception as e:
        logger.error(f"Error at create uers :  {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")
    
@user_router.get("/user_info")
def get_user_info_controller(user_info=Depends(authentication)):
    try:
        response =  get_users_information(user_info['email'])
        return response
    except Exception as e:
        logger.error(f"Error at getting users information : {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")

@user_router.post("/forgot_password")
def forgot_password(user: User_Email):
    try:
        if email_exists(user.email):
            reset_token = create_reset_token(user.email)
            res = send_reset_token_email(user.email, reset_token)
            if reset_token and res:
                return {"message": "Password reset email sent" ,"token":reset_token}
            else:
                return JSONResponse(status_code=500, content={"message":"Error sending email or generating token"})
        else:
            return JSONResponse(status_code=404, content={"message":"Email not found"})
    except Exception as e:
        logger.error(f"Error at forget password : {e}")
        raise HTTPException(status_code=500, detail=f"Error:{e}")
    

@user_router.post("/reset_password")
def reset_password(password_reset:Password_Reset):
    if token_exists(password_reset.token):
        update_password(password_reset.token, password_reset.new_password)
        return {"message": "Password reset successfully"}
    else:
        raise HTTPException(status_code=404, detail="Token not found or expired")
    
@user_router.post("/verify-email")
def verify_email_controller(verification: dict):
    try:
        response = verify_email_service(verification['token'])
        return response
    except Exception as e:
        print(e)
        return JSONResponse(status_code=500, content={"message": f"An error occurred: {str(e)}"})
