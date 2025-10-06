from pydantic import BaseModel 
from fastapi import UploadFile 
from typing import List, Optional , BinaryIO ,TextIO ,Any

class FormData(BaseModel):
    file:Optional[UploadFile] = None
    deck_name:str
    deck_id:str
    deck_type:str
    text_notes:str
    class Config:
        arbitrary_types_allowed = True


