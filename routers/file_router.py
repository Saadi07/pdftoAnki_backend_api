from fastapi import APIRouter  , HTTPException ,Depends , Form 
from services.file_service import generate_anki_flashcards_with_openai , generate_downloadable_links, flash_card_generation_status
from middleware.auth import authentication
import json
from utilities.utils import update_file_upload_status
from typing import Any
from config.logger import logger
import json
from pydantic_models.deck_models import DeckId

file_router = APIRouter(
    prefix="/api/file",
    tags=["file"],
    responses={404: {"description": "Not found"}},
)


@file_router.post("/generate_flash_card")
def upload_file_controller(deck_name = Form(...), text_notes = Form(""), file = Form(...), deck_id = Form(...), deck_type=Form(...), language=Form(...), question_amount = Form(...),
                           user_info=Depends(authentication)):
    

    # if not text_notes:
    #     text_notes = ""
    
    try:
        if(type(file)==str):    
            file = None

        if(text_notes==" "):
            text_notes = ""

        update_file_upload_status(deck_id, status='in-progress', progress=10)

        flash_cards =  generate_anki_flashcards_with_openai(file=file, deck_name=deck_name, text_notes=text_notes, deck_id=deck_id, user_info=user_info, deck_type=deck_type, language=language, question_amount=question_amount)
        
        return flash_cards
    except Exception as e:
       logger.error(f"Error at generating flash cards : {e}")
       update_file_upload_status(user_info, status='Completed', progress=100)
       raise HTTPException(status_code=500, detail=f"Error:{e}")
    

@file_router.post("/generate_downloadable_files")
def generate_downloadable_files_controller(changes = Form(...), user_info:str=Depends(authentication)):
    try:
        changes = json.loads(changes)
        flash_cards_list = changes['flashcards']
        deck_name = changes['deck_name']
        deck_type = changes['deck_type']
        deck_id = changes['deck_id']
        response = generate_downloadable_links(deck_name=deck_name,flash_card_array=flash_cards_list,deck_id=deck_id,deck_type=deck_type,user_info=user_info)
        return response
        
    except Exception as e:
       logger.error(f"Error at generating downloadable files : {e}")
       raise HTTPException(status_code=500, detail=f"Error:{e}")

    
@file_router.get("/get_uploaded_file_status")
def uploaded_file_status_controller(deck_id , user_info:str=Depends(authentication)):
    try: 
        response =  flash_card_generation_status(deck_id)
        return response
    except Exception as e:
       logger.error(f"Error at generating downloadable files : {e}")
       raise HTTPException(status_code=500, detail=f"Error:{e}")
    