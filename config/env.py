import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    API_TITLE = "Clue Insights API"
    API_VERSION = "v0.0.1"
    OPENAPI_VERSION = "3.1.0"
    OPENAPI_URL_PREFIX = "/doc"
    OPENAPI_SWAGGER_UI_PATH = "/swagger-ui"
    OPENAPI_SWAGGER_UI_URL = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/" #for online use

    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_VERIFY_SUB = os.getenv("JWT_VERIFY_SUB")

    API_SPEC_OPTIONS = {
    "servers": [
      {
        "url": "http://127.0.0.1:8000",
        "description": "Local development server"
        }
    ],
    "components": {
      "securitySchemes": {
        "BearerAuth": {
          "type": "http",
          "scheme": "bearer",
          "bearerFormat": "JWT",
        }
      }
    },
    "security": [{"BearerAuth": []}],
  }
