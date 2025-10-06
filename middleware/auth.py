from fastapi import Request , HTTPException
import jwt
from config.configuration import JWT_SECRET
from config.logger import logger

def authentication(request: Request):
    try:
        token = request.headers['token']
        information = jwt.decode(token,JWT_SECRET, algorithms="HS256")
        return information
    except Exception as e:
        # logger.error(f"Cannot authenticate request : {e}")
        raise HTTPException(status_code=401, detail="Not Authorized")

