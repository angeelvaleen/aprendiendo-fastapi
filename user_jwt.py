import os
import jwt
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("No se ha configurado SECRET_KEY")

ALGORITHM = "HS256"


def createToken(data: dict):
    token: str = jwt.encode(
        payload=data,
        key=SECRET_KEY,
        algorithm=ALGORITHM
    )
    return token


def validateToken(token: str):
    data: dict = jwt.decode(
        token,
        key=SECRET_KEY,
        algorithms=[ALGORITHM]
    )
    return data