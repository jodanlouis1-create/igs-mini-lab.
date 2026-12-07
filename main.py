import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import Tract, engine

load_dotenv(Path(__file__).with_name(".env"))
secret = os.environ["JWT_SECRET_KEY"]
if len(secret) < 32:
    raise RuntimeError("Run setup_local.py to configure a strong signing key.")
app = FastAPI(title="California IGS mini-lab")
bearer = OAuth2PasswordBearer(tokenUrl="token")


def rejected():
    return HTTPException(401, "Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"})


def current_user(token: str = Depends(bearer)):
    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    except jwt.InvalidTokenError:
        raise rejected()
    if claims["sub"] != "admin":
        raise rejected()
    return claims["sub"]


def database():
    with Session(engine) as session:
        yield session


@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends()):
    salt = bytes.fromhex(os.environ["ADMIN_SALT"])
    digest = hashlib.scrypt(form.password.encode(), salt=salt, n=16384, r=8, p=1).hex()
    if not hmac.compare_digest(digest, os.environ["ADMIN_HASH"]) or form.username != "admin":
        raise rejected()
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    token = jwt.encode({"sub": form.username, "exp": expires}, secret, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


@app.get("/users/me")
def profile(user=Depends(current_user)):
    return {"username": user}


@app.get("/tracts/")
def tracts(user=Depends(current_user), db=Depends(database)):
    return [tract.record() for tract in db.scalars(select(Tract).order_by(Tract.census_tract))]


@app.get("/tracts/{census_tract}")
def detail(census_tract: str, user=Depends(current_user), db=Depends(database)):
    tract = db.get(Tract, census_tract)
    if tract is None:
        raise HTTPException(404, "Tract not found")
    return tract.record()
