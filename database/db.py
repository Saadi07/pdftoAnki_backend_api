import pymongo
import sys
from config.logger import logger
from config.configuration import MONGODB_URI
try:
    myclient = pymongo.MongoClient(f"mongodb://{MONGODB_URI}", maxPoolSize=20)
    db = myclient["PDF2ANKI01"]
    # print("DATABASE SCRIPT CALLED  . . . .. . . . . . . . . . . . . .. .")
    try:
        db = myclient["PDF2ANKI01"]
        record = db['db_connections'].find_one({'user_id':"Backend"})
        if(record==None):
            column = db["db_connections"]
            document = {"user_id": "Backend", "Connected": True}
            column.insert_one(document)
    except:
        pass
    
    server_info = myclient.server_info()
    logger.info("Database connected")
   
except Exception as e:
    logger.error(f"Cannot connect to database : {e}")
    sys.exit("Exiting the code as database is not available")
