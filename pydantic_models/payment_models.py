from pydantic import BaseModel 
from fastapi import UploadFile
from typing import List, Optional , BinaryIO ,TextIO 

class Customer_ID(BaseModel):
    customer_id:str
    class Config:
        arbitrary_types_allowed = True


class Checkout_Session(BaseModel):
    customer_email:str
    plan_id:str
