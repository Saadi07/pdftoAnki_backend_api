
from pydantic import BaseModel 

class Deck(BaseModel):
    type: str
    name: str

class DeckId(BaseModel):
    deck_id: str