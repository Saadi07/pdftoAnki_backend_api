from fastapi import  APIRouter ,Depends, HTTPException 
from middleware.auth import authentication
from config.logger import logger
from pydantic_models.deck_models import Deck
from services.deck_service import get_deck_details_service, get_decks_service, create_deck_service

deck_router = APIRouter(
    prefix="/api/decks",
    tags=["file"],
    responses={404: {"description": "Not found"}},
)

@deck_router.get("/")
def get_decks_controller(user_info:str=Depends(authentication)):
    try:
        response =  get_decks_service(email=user_info['email'])
        return response
    except Exception as e:
       logger.error(f"Error while getting user decks : {e}")
       raise HTTPException(status_code=500, detail=f"Error:{e}")
    
@deck_router.post("/create_deck")
def create_deck_controller(deck:Deck, user_info=Depends(authentication)):
    try:
        response =  create_deck_service(dict(deck), user_info['email'])
        return response
    except Exception as e:
       logger.error(f"Error while creating user deck : {e}")
       raise HTTPException(status_code=500, detail=f"Error:{e}")
    

@deck_router.get("/detail/{deck_id}")
def get_deck_details_controller(deck_id: str, user_info=Depends(authentication)):
    try:
        response =  get_deck_details_service(deck_id)
        return response
    except Exception as e:
       logger.error(f"Error while getting details of deck : {e}")
       raise HTTPException(status_code=500, detail=f"Error:{e}")

