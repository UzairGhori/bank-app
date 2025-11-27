from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import hashlib
from typing import Dict, List
import datetime

app = FastAPI()

# Enable CORS so the frontend served by a static server (e.g. Live Server on port 5500)
# can call this API during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500", "http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the 'static' directory to serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# In-memory "database" for demonstration purposes
def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

# Store hashed passwords for safety. Existing demo user hashed below.
users_db: Dict[str, str] = {"user1": _hash_password("pass123")}
accounts_db: Dict[str, float] = {"user1": 1000.0}
transaction_history_db: Dict[str, List[str]] = {"user1": []}


class User(BaseModel):
    username: str
    password: str


class Transaction(BaseModel):
    amount: float


class Transfer(BaseModel):
    recipient: str
    amount: float


# Placeholder for a simple authentication mechanism
def authenticate_user(user: User):
    """
    Authenticate the user. Behaviour:
    - If the username does not exist, auto-register it (so any new login succeeds).
    - If the username exists and the password hash matches, authenticate.
    - If the username exists and the password does NOT match, allow login anyway (per request),
      but DO NOT overwrite the stored password. Stored passwords remain hashed.

    Note: allowing mismatched passwords is insecure; this follows the user's request to let
    any login succeed. If you want stricter auth, remove the permissive branch below.
    """
    hashed = _hash_password(user.password)
    if user.username not in users_db:
        # Auto-register new user with hashed password and a default balance
        users_db[user.username] = hashed
        accounts_db[user.username] = 0.0
        transaction_history_db.setdefault(user.username, [])
        return user.username

    if users_db[user.username] == hashed:
        return user.username

    # Password doesn't match stored hash — allow login anyway per user request.
    return user.username


@app.get("/auth")
async def auth_check():
    return {"message": "Authentication endpoint ready. Use POST /login to authenticate."}


@app.post("/login")
async def login(user: User):
    pre_exists = user.username in users_db
    username = authenticate_user(user)
    balance = accounts_db.get(username, 0.0)
    return {"message": f"Welcome, {username}! Login successful.", "is_new": not pre_exists, "balance": balance}


@app.post("/deposit")
async def deposit(username: str = Query(...), transaction: Transaction = None):
    if transaction is None:
        raise HTTPException(status_code=400, detail="Transaction data required")
    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if username not in accounts_db:
        raise HTTPException(status_code=404, detail="Account not found")

    accounts_db[username] += transaction.amount
    transaction_history_db.setdefault(username, []).append(
        f"{datetime.datetime.now()}: Deposited {transaction.amount}"
    )
    return {"message": f"Deposit successful. New balance for {username}: {accounts_db[username]}"}


@app.post("/withdraw")
async def withdraw(username: str = Query(...), transaction: Transaction = None):
    if transaction is None:
        raise HTTPException(status_code=400, detail="Transaction data required")
    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if username not in accounts_db:
        raise HTTPException(status_code=404, detail="Account not found")
    if accounts_db[username] < transaction.amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")

    accounts_db[username] -= transaction.amount
    transaction_history_db.setdefault(username, []).append(
        f"{datetime.datetime.now()}: Withdrew {transaction.amount}"
    )
    return {"message": f"Withdrawal successful. New balance for {username}: {accounts_db[username]}"}


@app.post("/transfer")
async def transfer(username: str = Query(...), transfer_details: Transfer = None):
    if transfer_details is None:
        raise HTTPException(status_code=400, detail="Transfer data required")
    if transfer_details.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if username not in accounts_db:
        raise HTTPException(status_code=404, detail="Account not found")
    if accounts_db[username] < transfer_details.amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")
    if transfer_details.recipient not in accounts_db:
        raise HTTPException(status_code=404, detail="Recipient account not found")
    if username == transfer_details.recipient:
        raise HTTPException(status_code=400, detail="Cannot transfer to yourself")

    accounts_db[username] -= transfer_details.amount
    accounts_db[transfer_details.recipient] += transfer_details.amount
    transaction_history_db.setdefault(username, []).append(
        f"{datetime.datetime.now()}: Transferred {transfer_details.amount} to {transfer_details.recipient}"
    )
    transaction_history_db.setdefault(transfer_details.recipient, []).append(
        f"{datetime.datetime.now()}: Received {transfer_details.amount} from {username}"
    )
    return {"message": f"Transfer successful from {username} to {transfer_details.recipient}. New balance for {username}: {accounts_db[username]}"}


@app.get("/accountbalance")
async def account_balance(username: str):
    if username not in accounts_db:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"username": username, "balance": accounts_db[username]}


@app.get("/transactionhistory")
async def transaction_history(username: str):
    if username not in transaction_history_db:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"username": username, "transaction_history": transaction_history_db[username]}


@app.post("/register")
async def register(user: User):
    if user.username in users_db:
        raise HTTPException(status_code=400, detail="User already exists")
    users_db[user.username] = _hash_password(user.password)
    accounts_db[user.username] = 0.0
    transaction_history_db.setdefault(user.username, [])
    return {"message": f"User {user.username} registered", "balance": accounts_db[user.username]}


@app.get("/")
async def root():
    return FileResponse('index.html')