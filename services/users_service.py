from database.db import db
from google.auth import jwt as google_jwt
from fastapi import UploadFile , HTTPException
from fastapi.responses import JSONResponse
from datetime import datetime, timedelta
from random import choices
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException
import jwt
from services.payment_service import check_subscription_status , get_plan_details_by_customer , check_stripe_customer_details, check_payment_intent,  check_checkout_session
from config.logger import logger
from config.configuration import JWT_SECRET , PAYMENT_PLANS , SESSION_HOURS, BREVO_API_KEY, RESET_PASSWORD_LINK, VERIFY_PASSWORD_LINK
import http.client
from passlib.hash import bcrypt
from utilities.utils import get_customer_subscribed_plan

configuration = sib_api_v3_sdk.Configuration()
configuration.api_key['api-key'] = BREVO_API_KEY

def call_beehive_api(email):
    try:
        conn = http.client.HTTPSConnection("api.beehiiv.com")

        payload = "{\n  \"email\": \""+email+"\",\n  \"reactivate_existing\": false,\n  \"send_welcome_email\": false,\n  \"utm_source\": \"PDF2AnkiLegacy\",\n  \"utm_campaign\": \"login\",\n  \"utm_medium\": \"organic\",\n  \"referring_site\": \"app.pdf2-anki.com\"\n}"

        headers = {
            'Content-Type': "application/json",
            'Accept': "application/json",
            'Authorization': "Bearer 9aysChcP7ANvXxv4ept6d0JDs6DCFNxs7HhuFufylMtIFQDBWDvOcBlC6WXuVznp"
        }
        

        conn.request("POST", "/v2/publications/pub_37b5d4ed-741d-413b-90f3-c1d4e1d699c7/subscriptions", payload, headers)

        res = conn.getresponse()
        data = res.read()

    except Exception as e:
        logger.error("Unable to request beehive API")

def signup(email: str, username: str, password: str, login_method: str = "simple"):
    try:
        existing_user = db["users"].find_one(
            {"email": email}
        )

        if (existing_user):
            user_login_method = existing_user.get("login_method", "simple")
            if user_login_method == "google":
                return JSONResponse(status_code=403, content={"message":"You have logged in with Google with this email - please select the Sign in with Google option."})
            
            return JSONResponse(
                    status_code=400,
                    content={"message": "User already exist with this email"}
                )
        
        hashed_password = bcrypt.hash(password)
        expires_at = datetime.utcnow() + timedelta(hours=1)
        token = jwt.encode({"email": email, "exp": expires_at}, JWT_SECRET, algorithm='HS256')

        user_document = {
            "email": email,
            "username": username,
            "password": hashed_password,
            "login_method": login_method,
            "is_verified": False,
            "verification_token":  token
        }

        result = db["users"].insert_one(user_document)

        if result.acknowledged:

            send_verification_email(email, token)

            return {"status": "success", "message": "User registered successfully. Check your email for verification."}
        else:
            raise HTTPException(status_code=500, detail="Failed to register user")
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"message": f"An error occurred: {str(e)}"}
        )
    
def login(email: str, password: str, login_method: str = "simple"):
    try:
        user_document = db["users"].find_one({"email": email})

        if not user_document:
            return JSONResponse(status_code=404, content={"message": "User not found"})

        is_verified = user_document.get("is_verified", False)
        stored_password = user_document.get("password", "")
        login_method = user_document.get("login_method", "google")

        if login_method == "google":
            return JSONResponse(status_code=403, content={"message": "You have logged in with Google - please select the Sign in with Google option."})

        if login_method == "simple":
            if not stored_password or not bcrypt.verify(password, stored_password):
                return JSONResponse(status_code=401, content={"message":"Incorrect password"})
        

        if not is_verified:
            # User is not verified, send a new verification email with a new token
            expires_at = datetime.utcnow() + timedelta(hours=1)
            token = jwt.encode({"email": email, "exp": expires_at}, JWT_SECRET, algorithm='HS256')
            db['users'].update_one({"email": email}, {"$set": {"verification_token": token}})
            send_verification_email(email, token)
            return JSONResponse(status_code=403, content={"message": "Email not verified. A new verification email has been sent.","token": token})

        number_of_generations = 0
        subscribed_plan = get_customer_subscribed_plan(email)

        plan_details = db['packages'].find_one({'plan_name': subscribed_plan})
        payload = {
            "email": email,
            "name": user_document['username'],
            "subscribed_plan": subscribed_plan,
            "exp": datetime.utcnow() + timedelta(hours=SESSION_HOURS),
            "word_limit": plan_details['word_count_limit'],
            "file_size_limit": plan_details['file_size_limit_mb'],
            "daily_flash_card_limit": plan_details['pdfs_limit_per_day'],
            "number_of_generations": number_of_generations
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
        return {"token": token}

    except Exception as e:
        return JSONResponse(status_code=500, content={"message": f"An error occurred: {str(e)}"})

def google_login_service(token:str, login_method:str='google'):
    json_information = google_jwt.decode(token,certs=None,verify=False)
    email = json_information['email']
    existing_record = db["users"].find_one({"email":email})
    number_of_generations = 0
    subscribed_plan = None

    if (existing_record):
        login_method = existing_record.get("login_method", "google")

    if (login_method == "simple"):
        return JSONResponse(status_code=403,  content={"message":"You've previously logged in using a different method with this email address. Please choose the appropriate login method"})
    #daily_limit = db['users_daily_limit'].find_one({'email':email})

    #if(daily_limit!=None):
     #   number_of_generations = daily_limit['flash_card_count']
    
    if (email == "saadiawan09@gmail.com" or email== "syed.ammar.98sep@gmail.com" or email=="mfk.khan2020@gmail.com" or email =="vivek@linuxpakistan.org"):
        if(existing_record==None):
            record = db["users"].insert_one({"email":email,"subscribed_plan":"life_time"})  

        try:
            number_of_generations = existing_record['flash_card_count']
        except:
            db["users"].update_one({'email': email},{'$set': {'flash_card_count': number_of_generations}}, upsert=False)

        record = db["users"].update_one({'email': email},{'$set': {'flash_card_count': 0}}, upsert=False) 
        payload = {"email": email,"subscribed_plan":"life_time","exp": datetime.utcnow() + timedelta(hours=SESSION_HOURS) , "word_limit":50000 , "file_size_limit":200,"daily_flash_card_limit":10,"number_of_generations":0}
        token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
        return {"token":token}

    customer_details = check_stripe_customer_details(email)
    if(customer_details['is_customer']):
        user_is_life_time = check_checkout_session(customer_details["customer_id"])
        if (user_is_life_time):
            subscribed_plan="life_time"
        else:
            user_is_subscribed = check_subscription_status(customer_details['customer_id'])
            if(user_is_subscribed):
                    user_current_plan_details = get_plan_details_by_customer(customer_details['customer_id'])
                    
                    # This condition is added to handle client manually added yearly guest users
                    if user_current_plan_details['id'] in PAYMENT_PLANS:
                        subscribed_plan = PAYMENT_PLANS[user_current_plan_details['id']]
                    else:
                        subscribed_plan = 'yearly' 
            else:
                subscribed_plan = 'free'
    else:
        subscribed_plan = 'free'


    if(existing_record==None):
        record = db["users"].insert_one({"email":email,"subscribed_plan":subscribed_plan, "flash_card_count": number_of_generations, "login_method": login_method})
        call_beehive_api(email)
    else:
        try:
            number_of_generations = existing_record['flash_card_count']
        except:
            db["users"].update_one({'email': email},{'$set': {'flash_card_count': number_of_generations}}, upsert=False)

        record = db["users"].update_one({'email': email},{'$set': {  'subscribed_plan': subscribed_plan}}, upsert=False) 
    
    plan_details = db['packages'].find_one({'plan_name':subscribed_plan})
    payload = {"email": email,"name":email,"subscribed_plan":subscribed_plan,"exp": datetime.utcnow() + timedelta(hours=SESSION_HOURS) , "word_limit":plan_details['word_count_limit'] , "file_size_limit":plan_details['file_size_limit_mb'],"daily_flash_card_limit":plan_details['pdfs_limit_per_day'],"number_of_generations":number_of_generations}
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return {"token":token}



# for backend testing only.
def create_user_service(email:str, login_method:str='google'):
    existing_record = db["users"].find_one({"email":email})
    
    number_of_generations = 0
    #daily_limit = db['users_daily_limit'].find_one({'email':email})
    #if(daily_limit!=None):
     #   number_of_generations = daily_limit['flash_card_count']
    subscribed_plan = None

    if (existing_record):
        login_method = existing_record.get("login_method", "google")

    if (login_method == "simple"):
        return JSONResponse(status_code=403, content={"message":"You've previously logged in using a different method with this email address. Please choose the appropriate login method"})

    if (email == "saadiawan09@gmail.com" or email== "syed.ammar.98sep@gmail.com" or email=="mfk.khan2020@gmail.com"):
        if(existing_record==None):
            record = db["users"].insert_one({"email":email,"subscribed_plan":"life_time"})
        try:
            number_of_generations = existing_record['flash_card_count']
        except:
            db["users"].update_one({'email': email},{'$set': {'flash_card_count': number_of_generations}}, upsert=False)

        record = db["users"].update_one({'email': email},{'$set': {'flash_card_count': 0}}, upsert=False) 
        payload = {"email": email,"subscribed_plan":"life_time","exp": datetime.utcnow() + timedelta(hours=SESSION_HOURS) , "word_limit":50000 , "file_size_limit":200,"daily_flash_card_limit":10,"number_of_generations":0}
        token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
        return {"token":token}
    

    customer_details = check_stripe_customer_details(email) # Done
    if(customer_details['is_customer']): # Done
        user_is_life_time = check_checkout_session(customer_details["customer_id"])
        if (user_is_life_time):
             subscribed_plan="life_time"
        else:
            user_is_subscribed = check_subscription_status(customer_details['customer_id'])
            if(user_is_subscribed):
                    user_current_plan_details = get_plan_details_by_customer(customer_details['customer_id'])
                    
                    # This condition is added to handle client manually added yearly guest users
                    if user_current_plan_details['id'] in PAYMENT_PLANS:
                        subscribed_plan = PAYMENT_PLANS[user_current_plan_details['id']]
                    else:
                        subscribed_plan = 'yearly' 
            else:
                subscribed_plan = 'free'
    else:
        subscribed_plan = 'free'

    if(existing_record==None):
        record = db["users"].insert_one({"email":email,"subscribed_plan":subscribed_plan, "flash_card_count": number_of_generations, "login_method": login_method})
        call_beehive_api(email)
    else:
        try:
            number_of_generations = existing_record['flash_card_count']
        except:
            db["users"].update_one({'email': email},{'$set': {'flash_card_count': number_of_generations}}, upsert=False)

        record = db["users"].update_one({'email': email},{'$set': {  'subscribed_plan': subscribed_plan}}, upsert=False)

    plan_details = db['packages'].find_one({'plan_name':subscribed_plan})
    payload = {"email": email,"name":email,"subscribed_plan":subscribed_plan,"exp": datetime.utcnow() + timedelta(hours=SESSION_HOURS) , "word_limit":plan_details['word_count_limit'] , "file_size_limit":plan_details['file_size_limit_mb'],"daily_flash_card_limit":plan_details['pdfs_limit_per_day'],"number_of_generations":number_of_generations}
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return {"token":token}


def configure_user_limit(user_info:dict , file:UploadFile ):

    plan = user_info['subscribed_plan']
    # print("user", user_info)
    #user_limit = db['users'].find_one({'email':user_info['email']})
    user_limits = db['users'].find_one({'email': user_info['email']}, projection={'flash_card_count': True, '_id': False })
    current_limits = None
    if(user_limits!=None):
        current_limits = user_limits.get('flash_card_count', None)
        
    plan_details = db['packages'].find_one({'plan_name':plan})
    flash_card_count = 0
    file_size_exceeded = False

    if(current_limits==None):
        #db['users_daily_limit'].insert_one({'email':user_info['email'],'flash_card_count':0})
        db['users'].update_one({'email': user_info["email"]}, {'$set': {'flash_card_count': 0}})
    else:
        flash_card_count = current_limits

    if(file!=None):
        file.file.seek(0, 2)  # Move to the end of the file
        file_size = file.file.tell()  # Get the file size
        file.file.seek(0)  
        if( (round((file_size) / 1000000 , 2)) > plan_details['file_size_limit_mb'] ):
            file_size_exceeded = True
           

    return plan_details , flash_card_count , file_size_exceeded


def check_user_word_count_limit(word_count , word_count_limit):
    word_count_exceeded = False
    if(word_count > word_count_limit):
        word_count_exceeded = True
    
    return word_count_exceeded

def get_flash_card_count_service(email):

    user_limits = db['users'].find_one({'email': email}, projection={'flash_card_count': True, '_id': False})
    flash_card_count = user_limits.get('flash_card_count', 0)
    response = {"flash_card_count": flash_card_count}
    
    return response


def get_users_information(user_email):

    user_data = db["users"].find_one({"email":user_email})
    user_name = user_email

    if("username" in user_data):
        user_name = user_data['username']

    customer_details = check_stripe_customer_details(user_email)
    if(customer_details['is_customer']):
        user_is_life_time = check_checkout_session(customer_details["customer_id"])
        if (user_is_life_time):
            subscribed_plan="life_time"
        else:
            user_is_subscribed = check_subscription_status(customer_details['customer_id'])
            if(user_is_subscribed):
                    user_current_plan_details = get_plan_details_by_customer(customer_details['customer_id'])
                    
                    # This condition is added to handle client manually added yearly guest users
                    if user_current_plan_details['id'] in PAYMENT_PLANS:
                        subscribed_plan = PAYMENT_PLANS[user_current_plan_details['id']]
                    else:
                        subscribed_plan = 'yearly' 
            else:
                subscribed_plan = 'free'
    else:
        subscribed_plan = 'free'

    plan_details = db['packages'].find_one({'plan_name':subscribed_plan})
    data = {"email": user_email,"name":user_name, "subscribed_plan":subscribed_plan , "word_limit":plan_details['word_count_limit'] , "file_size_limit":plan_details['file_size_limit_mb'], "daily_flash_card_limit":plan_details['pdfs_limit_per_day'], "number_of_generations":user_data['flash_card_count']}
    return data

def create_reset_token(email):
    expires_at = datetime.utcnow() + timedelta(hours=1)
    token = jwt.encode({"email": email, "exp": expires_at}, JWT_SECRET, algorithm='HS256')

    db["password_reset_tokens"].update_one(
        {"email": email},
        {"$set": {"token": token, "expires_at": expires_at}},
        upsert=True
    )

    return token

def email_exists(email):
    user = db['users'].find_one({"email": email, "login_method": "simple"})
    return user is not None

def token_exists(token):
    now = datetime.utcnow()
    token_doc = db['password_reset_tokens'].find_one({"token": token, "expires_at": {"$gt": now}})
    return token_doc is not None

def update_password(token, new_password):
    decoded_token = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
    email = decoded_token['email']
    hashed_password = bcrypt.using(rounds=12).hash(new_password)
    db['users'].update_one({"email": email}, {"$set": {"password": hashed_password}})
    
def send_reset_token_email(email, token):
    subject = "Reset Your Password"
    html_content = f"<html><body><p>Click on the link to reset your password: <a href='{RESET_PASSWORD_LINK}?token={token}'>Reset Password</a></p></body></html>"
    return send_email(email, subject, html_content)

def send_verification_email(email, token):
    subject = "Verify Your Email"
    html_content = f"<html><body><p>Click on the link to verify your email: <a href='{VERIFY_PASSWORD_LINK}?token={token}'>Verify Email</a></p></body></html>"
    return send_email(email, subject, html_content)
        
def send_email(email, subject, html_content):
    api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))
    sender = {"name": "XonLabs Limited", "email": "hi@xon.so"}
    reply_to = {"name": "XonLabs Limited", "email": "hi@xon.so"}
    to = [{"email": email, "name": email}]

    send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
        to=to, reply_to=reply_to, html_content=html_content, sender=sender, subject=subject
    )

    try:
        api_response = api_instance.send_transac_email(send_smtp_email)
        if api_response.message_id:
            return True
        else:
            return False

    except ApiException as e:
        logger.error(f"Exception when calling SMTPApi->send_transac_email: {e}\n")
        return False
    
def verify_email_service(token: str):
        
        decoded_token = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        email = decoded_token["email"]

        user = db["users"].find_one({"email": email, "is_verified": False, "verification_token": token})
        if user:
            # Update the user's verification status
            db["users"].update_one({"email": email}, {"$set": {"is_verified": True}})
            return {"status": "success", "message": "Email verified successfully"}
        else:
            return JSONResponse(status_code=400, content={"message":"Invalid token or user already verified"})
