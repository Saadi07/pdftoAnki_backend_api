from database.db import db
from fastapi.responses import JSONResponse
from bson import ObjectId

ALLOWED_DECK_TYPES = {"cloze", "anki", "mcq"}

def create_deck_service(deck:dict, email: str):
 
    if deck['type'].lower() not in ALLOWED_DECK_TYPES:
        return JSONResponse(status_code=400, content={"message": f"Invalid deck type. Allowed types are {', '.join(ALLOWED_DECK_TYPES)}."})

    existing_deck = db["decks"].find_one({"user_email": email, "deck_name": {"$regex": f"^{deck['name']}$", "$options": "i"}})

    if existing_deck:
        return JSONResponse(status_code=409, content={"message": f"Deck '{deck['name']}' already exists. Choose a unique deck name."})
    
    new_deck = {
        "user_email": email,
        "deck_name": deck['name'],
        "deck_type": deck['type'],
        "status":"in-progress",
        "progress":0
    }

    try:
        result = db["decks"].insert_one(new_deck)
        inserted_id = str(result.inserted_id)
        return {"deck_id":inserted_id , "deck_name":deck['name'] , "deck_type":deck['type']}
    
    except Exception as e:
        return JSONResponse(status_code=500, content={"message": f"An error occurred while creating the deck: {str(e)}"})

    # return JSONResponse(status_code=200, content={"message": f"Deck '{deck_name}' created successfully.", "deck_info": inserted_deck})

def get_decks_service(email: str):
    decks = db["decks"].find({'user_email': email,"status":"completed"},{"_id": 1, "deck_name": 1, "deck_type": 1 , "total_flash_cards":1})
    # decks = db["decks"].find({'user_email': email})
    decks_list = []

    for deck in decks:
            
        deck['_id'] = str(deck['_id'])
        decks_list.append(deck)

    return {"decks": decks_list}

def get_deck_details_service(deck_id: str):
    deck = db["decks"].find_one({'_id': ObjectId(deck_id)})
    if deck:
        deck['_id'] = str(deck['_id'])
        return deck
    else:
        return JSONResponse(status_code=404, detail="Deck not found")