from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, validator, EmailStr
from typing import List, Optional, Dict, Any
from passlib.context import CryptContext
from datetime import datetime, timedelta
import jwt
import uuid
import os
import logging
from pathlib import Path
from dotenv import load_dotenv
import mercadopago
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="E-commerce API", version="1.0.0")
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"

# Mercado Pago SDK initialization (will be configured when user provides keys)
mp_sdk = None
if os.environ.get("MERCADO_PAGO_ACCESS_TOKEN"):
    mp_sdk = mercadopago.SDK(os.environ.get("MERCADO_PAGO_ACCESS_TOKEN"))

# Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    password_hash: str
    name: str
    is_admin: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Category(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None

class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    price: float
    category_id: str
    stock: int = 0
    image_url: Optional[str] = None
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
    category_id: str
    stock: int = 0
    image_url: Optional[str] = None

class CartItem(BaseModel):
    product_id: str
    quantity: int

class Cart(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    items: List[CartItem] = []
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    items: List[Dict[str, Any]]  # Product details with quantities
    total: float
    status: str = "pending"  # pending, processing, completed, cancelled
    payment_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class PaymentItem(BaseModel):
    id: str
    title: str
    description: str
    category_id: str = "others"
    quantity: int
    unit_price: float
    currency_id: str = "BRL"

class PayerInfo(BaseModel):
    name: str
    surname: str
    email: EmailStr
    identification_type: str = "CPF"
    identification_number: str

class CreatePaymentRequest(BaseModel):
    items: List[PaymentItem]
    payer: PayerInfo
    order_id: str

# Auth functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = await db.users.find_one({"email": email})
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return User(**user)

async def get_admin_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

# API Routes

# Auth routes
@api_router.post("/register")
async def register(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    hashed_password = hash_password(user_data.password)
    user = User(
        email=user_data.email,
        password_hash=hashed_password,
        name=user_data.name
    )
    
    await db.users.insert_one(user.dict())
    
    # Create access token
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "is_admin": user.is_admin
        }
    }

@api_router.post("/login")
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user["email"]}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "is_admin": user["is_admin"]
        }
    }

@api_router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "is_admin": current_user.is_admin
    }

# Category routes
@api_router.get("/categories")
async def get_categories():
    categories = await db.categories.find().to_list(1000)
    return [Category(**category) for category in categories]

@api_router.post("/categories")
async def create_category(category_data: CategoryCreate, admin_user: User = Depends(get_admin_user)):
    category = Category(**category_data.dict())
    await db.categories.insert_one(category.dict())
    return category

@api_router.delete("/categories/{category_id}")
async def delete_category(category_id: str, admin_user: User = Depends(get_admin_user)):
    result = await db.categories.delete_one({"id": category_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    return {"message": "Category deleted successfully"}

# Product routes
@api_router.get("/products")
async def get_products(category_id: Optional[str] = None):
    query = {"active": True}
    if category_id:
        query["category_id"] = category_id
    
    products = await db.products.find(query).to_list(1000)
    return [Product(**product) for product in products]

@api_router.post("/products")
async def create_product(product_data: ProductCreate, admin_user: User = Depends(get_admin_user)):
    # Verify category exists
    category = await db.categories.find_one({"id": product_data.category_id})
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    product = Product(**product_data.dict())
    await db.products.insert_one(product.dict())
    return product

@api_router.put("/products/{product_id}")
async def update_product(product_id: str, product_data: ProductCreate, admin_user: User = Depends(get_admin_user)):
    result = await db.products.update_one(
        {"id": product_id},
        {"$set": product_data.dict()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    
    updated_product = await db.products.find_one({"id": product_id})
    return Product(**updated_product)

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, admin_user: User = Depends(get_admin_user)):
    result = await db.products.update_one(
        {"id": product_id},
        {"$set": {"active": False}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deactivated successfully"}

# Cart routes
@api_router.get("/cart")
async def get_cart(current_user: User = Depends(get_current_user)):
    cart = await db.carts.find_one({"user_id": current_user.id})
    if not cart:
        # Create empty cart
        cart = Cart(user_id=current_user.id)
        await db.carts.insert_one(cart.dict())
    else:
        cart = Cart(**cart)
    
    # Get product details for cart items
    cart_with_products = []
    for item in cart.items:
        product = await db.products.find_one({"id": item.product_id})
        if product:
            cart_with_products.append({
                "product": Product(**product),
                "quantity": item.quantity
            })
    
    return cart_with_products

@api_router.post("/cart/add")
async def add_to_cart(cart_item: CartItem, current_user: User = Depends(get_current_user)):
    # Verify product exists
    product = await db.products.find_one({"id": cart_item.product_id, "active": True})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Get or create cart
    cart = await db.carts.find_one({"user_id": current_user.id})
    if not cart:
        cart = Cart(user_id=current_user.id, items=[cart_item])
        await db.carts.insert_one(cart.dict())
    else:
        # Update existing cart
        cart = Cart(**cart)
        existing_item = None
        for i, item in enumerate(cart.items):
            if item.product_id == cart_item.product_id:
                existing_item = i
                break
        
        if existing_item is not None:
            cart.items[existing_item].quantity += cart_item.quantity
        else:
            cart.items.append(cart_item)
        
        cart.updated_at = datetime.utcnow()
        await db.carts.update_one(
            {"user_id": current_user.id},
            {"$set": cart.dict()}
        )
    
    return {"message": "Item added to cart"}

@api_router.delete("/cart/remove/{product_id}")
async def remove_from_cart(product_id: str, current_user: User = Depends(get_current_user)):
    cart = await db.carts.find_one({"user_id": current_user.id})
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    cart = Cart(**cart)
    cart.items = [item for item in cart.items if item.product_id != product_id]
    cart.updated_at = datetime.utcnow()
    
    await db.carts.update_one(
        {"user_id": current_user.id},
        {"$set": cart.dict()}
    )
    
    return {"message": "Item removed from cart"}

@api_router.delete("/cart/clear")
async def clear_cart(current_user: User = Depends(get_current_user)):
    await db.carts.update_one(
        {"user_id": current_user.id},
        {"$set": {"items": [], "updated_at": datetime.utcnow()}}
    )
    return {"message": "Cart cleared"}

# Payment routes (Mercado Pago integration)
@api_router.post("/create-payment")
async def create_payment(payment_request: CreatePaymentRequest, current_user: User = Depends(get_current_user)):
    if not mp_sdk:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment service not configured"
        )
    
    try:
        # Prepare preference data for Mercado Pago
        preference_data = {
            "items": [item.dict() for item in payment_request.items],
            "payer": {
                "name": payment_request.payer.name,
                "surname": payment_request.payer.surname,
                "email": payment_request.payer.email,
                "identification": {
                    "type": payment_request.payer.identification_type,
                    "number": payment_request.payer.identification_number
                }
            },
            "back_urls": {
                "success": f"{os.environ.get('FRONTEND_URL', 'http://localhost:3000')}/payment/success",
                "failure": f"{os.environ.get('FRONTEND_URL', 'http://localhost:3000')}/payment/failure",
                "pending": f"{os.environ.get('FRONTEND_URL', 'http://localhost:3000')}/payment/pending"
            },
            "notification_url": f"{os.environ.get('BACKEND_URL', 'http://localhost:8000')}/api/webhook/mercadopago",
            "auto_return": "approved",
            "external_reference": payment_request.order_id,
            "payment_methods": {
                "excluded_payment_methods": [],
                "excluded_payment_types": [],
                "installments": 12
            },
            "statement_descriptor": "LOJA_ECOMMERCE"
        }
        
        # Create preference using Mercado Pago SDK
        result = mp_sdk.preference().create(preference_data)
        
        if result["status"] == 201:
            preference = result["response"]
            
            return {
                "preference_id": preference["id"],
                "init_point": preference["init_point"],
                "sandbox_init_point": preference["sandbox_init_point"],
                "status": "created"
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to create payment preference")
            
    except Exception as e:
        logging.error(f"Payment creation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@api_router.post("/webhook/mercadopago")
async def mercadopago_webhook(request: Request, background_tasks: BackgroundTasks):
    try:
        # Parse notification data
        notification_data = await request.json()
        
        if notification_data.get("type") == "payment":
            payment_id = notification_data.get("data", {}).get("id")
            
            if payment_id:
                # Process payment notification in background
                background_tasks.add_task(process_payment_notification, payment_id)
                
                return {"status": "received"}
        
        return {"status": "ignored"}
        
    except Exception as e:
        logging.error(f"Webhook processing error: {str(e)}")
        return {"status": "error", "message": str(e)}

async def process_payment_notification(payment_id: str):
    try:
        if not mp_sdk:
            return
            
        # Retrieve payment details from Mercado Pago
        payment_result = mp_sdk.payment().get(payment_id)
        
        if payment_result["status"] == 200:
            payment_data = payment_result["response"]
            
            # Update order status based on payment status
            external_reference = payment_data.get("external_reference")
            payment_status = payment_data.get("status")
            
            if external_reference:
                order_status = "processing" if payment_status == "approved" else "cancelled"
                await db.orders.update_one(
                    {"id": external_reference},
                    {"$set": {
                        "status": order_status,
                        "payment_id": payment_id
                    }}
                )
                
    except Exception as e:
        logging.error(f"Payment notification processing error: {str(e)}")

# Order routes
@api_router.post("/orders")
async def create_order(current_user: User = Depends(get_current_user)):
    # Get user's cart
    cart = await db.carts.find_one({"user_id": current_user.id})
    if not cart or not cart.get("items"):
        raise HTTPException(status_code=400, detail="Cart is empty")
    
    # Calculate total and prepare order items
    order_items = []
    total = 0
    
    for item in cart["items"]:
        product = await db.products.find_one({"id": item["product_id"], "active": True})
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {item['product_id']} not found")
        
        if product["stock"] < item["quantity"]:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for {product['name']}")
        
        item_total = product["price"] * item["quantity"]
        total += item_total
        
        order_items.append({
            "product_id": product["id"],
            "name": product["name"],
            "price": product["price"],
            "quantity": item["quantity"],
            "total": item_total
        })
    
    # Create order
    order = Order(
        user_id=current_user.id,
        items=order_items,
        total=total
    )
    
    await db.orders.insert_one(order.dict())
    
    # Clear cart
    await db.carts.update_one(
        {"user_id": current_user.id},
        {"$set": {"items": []}}
    )
    
    return order

@api_router.get("/orders")
async def get_user_orders(current_user: User = Depends(get_current_user)):
    orders = await db.orders.find({"user_id": current_user.id}).to_list(1000)
    return [Order(**order) for order in orders]

@api_router.get("/admin/orders")
async def get_all_orders(admin_user: User = Depends(get_admin_user)):
    orders = await db.orders.find().to_list(1000)
    return [Order(**order) for order in orders]

# Include the router in the main app
app.include_router(api_router)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

# Initialize admin user on startup
@app.on_event("startup")
async def create_admin_user():
    admin_user = await db.users.find_one({"email": "admin@loja.com"})
    if not admin_user:
        admin = User(
            email="admin@loja.com",
            password_hash=hash_password("admin123"),
            name="Administrador",
            is_admin=True
        )
        await db.users.insert_one(admin.dict())
        print("Admin user created: admin@loja.com / admin123")