import os
from pathlib import Path
from dotenv import load_dotenv
import json
import yaml
# Loading Enviornment Vairables
# dotenv_path = Path('./config/.env')
# load_dotenv(dotenv_path=dotenv_path)


def load_blob_config():
    dir_root = "./config/blob_config.yaml"
    with open(dir_root,"r") as yamlfile:
        return yaml.load(yamlfile, Loader=yaml.FullLoader)

OPEN_AI_API_KEY=os.environ["OPEN_AI_API_KEY"]
OPEN_AI_API_KEY = os.environ['OPEN_AI_API_KEY']
OPEN_AI_API_TYPE = os.environ["OPEN_AI_API_TYPE"]
OPEN_AI_API_BASE = os.environ["OPEN_AI_API_BASE"]
OPEN_AI_API_VERSION = os.environ["OPEN_AI_API_VERSION"]
MODEL_VARIATION= os.environ["MODEL_VARIATION"]
STRIPE_API_KEY = os.environ["STRIPE_API_KEY"]
MONTHLY_PLAN_ID = os.environ["MONTHLY_PLAN_ID"]
YEARLY_PLAN_ID = os.environ["YEARLY_PLAN_ID"]
LIFETIME_PLAN_ID = os.environ["LIFETIME_PLAN_ID"]
NEW_MONTHLY_PLAN_ID = os.environ["NEW_MONTHLY_PLAN_ID"]
NEW_YEARLY_PLAN_ID = os.environ["NEW_YEARLY_PLAN_ID"]
NEW_QUARTERLY_PLAN_ID = os.environ["NEW_QUARTERLY_PLAN_ID"]
JWT_SECRET = os.environ["JWT_SECRET"]
PAYMENT_PLANS = json.loads(os.environ["PAYMENT_PLANS"])
SESSION_HOURS = int(os.environ["SESSION_HOURS"])
MONGODB_URI = os.environ["MONGODB_URI"]
HELICONE_API_KEY = os.environ["HELICONE_API_KEY"]
BREVO_API_KEY= os.environ["BREVO_API_KEY"]
RESET_PASSWORD_LINK= os.environ["RESET_PASSWORD_LINK"]
VERIFY_PASSWORD_LINK= os.environ["VERIFY_PASSWORD_LINK"]
BLOB_CONFIG = load_blob_config()