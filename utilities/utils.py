import hashlib
from database.db import db
import datetime
from services.payment_service import check_subscription_status , get_plan_details_by_customer , check_stripe_customer_details, check_checkout_session
from config.configuration import PAYMENT_PLANS
from azure.storage.blob import ContainerClient
from bson import ObjectId


def check_file_hash(user_email , file):
    
    sha256_hash = hashlib.sha256()

    for byte_block in iter(lambda: file.read(4096), b""):
        sha256_hash.update(byte_block)

    file_hash = sha256_hash.hexdigest()
    record = db['files'].find_one({"file_hash":file_hash})
    if(record==None):
        new_record = db['files'].insert_one({'user_email':user_email,'file_hash':file_hash,"timestamp":datetime.datetime.now(tz=datetime.timezone.utc)})
        return True
    return False


def check_text_hash(input_text , user_email):
   
    hasher = hashlib.sha256()
    hasher.update(input_text.encode('utf-8'))

    text_hash = hasher.hexdigest()
    record = db['text'].find_one({"text_hash":text_hash})
    
    if(record==None):
        new_record = db['text'].insert_one({'user_email':user_email,'text_hash':text_hash,"timestamp":datetime.datetime.now(tz=datetime.timezone.utc)})
        return True
    return False

def update_file_upload_status(deck_id, status, progress):
    db["decks"].update_one({'_id': ObjectId(deck_id)},{'$set': {'status': status, 'progress': progress}}, upsert=False)


def generate_file_hash(input_text):
   
    hasher = hashlib.sha256()
    hasher.update(input_text.encode('utf-8'))

    text_hash = hasher.hexdigest()

    return text_hash


def get_customer_subscribed_plan(email):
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
        return subscribed_plan


def upload_original_pdf(file_data,file_name,connection_string, container_name ,user_email):
    container_client = ContainerClient.from_connection_string(connection_string , container_name)
    blob_client = container_client.get_blob_client(user_email+"__"+file_name)

    try:
        blob_client.upload_blob(file_data)
        return blob_client.url

    except Exception as e:
        print(e)
        return blob_client.url
    

def upload_flashcard_files(file_data,connection_string, container_name ,user_email , deck_name , category):
    container_client = ContainerClient.from_connection_string(connection_string , container_name)
    blob_client = None
   
    if(category=="anki"):
        blob_client = container_client.get_blob_client(user_email+"__"+deck_name+"__"+category+".apkg")  
    elif(category=="text"):
        blob_client = container_client.get_blob_client(user_email+"__"+deck_name+"__"+category+".txt")  
    elif(category=="flashcard_mcq_pdf" or category=="flashcard_pdf"):
        blob_client = container_client.get_blob_client(user_email+"__"+deck_name+"__"+category+".pdf")  
    
    try:
        blob_client.upload_blob(file_data)
        return blob_client.url
    except Exception as e:
        print(e)
        return blob_client.url


def del_flashcard_files(connection_string, container_name ,user_email , deck_name , category):
    container_client = ContainerClient.from_connection_string(connection_string , container_name)
    blob_client = None
   
    if(category=="anki"):
        blob_client = container_client.get_blob_client(user_email+"__"+deck_name+"__"+category+".apkg")  
    elif(category=="text"):
        blob_client = container_client.get_blob_client(user_email+"__"+deck_name+"__"+category+".txt")  
    elif(category=="flashcard_mcq_pdf" or category=="flashcard_pdf"):
        blob_client = container_client.get_blob_client(user_email+"__"+deck_name+"__"+category+".pdf")  
    
    try:
        blob_client.delete_blob(delete_snapshots="include")
    except Exception as e:
        print(e)

# def upload_file(file_data, file_name , ):
#     container_client = ContainerClient.from_connection_string(connection_string , container_name)
#     print("uploading starts . .. . . ")
#     blob_client = container_client.get_blob_client(deck_name)
#     blob_client.upload_blob(file_data)
#     print(blob_client.url)
#     print('file uploaded.')