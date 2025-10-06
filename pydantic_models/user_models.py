from pydantic import BaseModel 
from fastapi import UploadFile
from typing import List, Optional , BinaryIO ,TextIO  , Any

class User(BaseModel):
    email: str
    password: str
    username: str
    class Config:
        arbitrary_types_allowed = True

class User_Email(BaseModel):
    email:str

class Password_Reset(BaseModel):
    token:str
    new_password:str

class Google_Token(BaseModel):
    google_token:str

class Google_Test(BaseModel):
    email: str