#!/usr/bin/env python3
"""
Script para inicializar o banco de dados com dados de exemplo
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path
import uuid
from datetime import datetime

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

async def seed_categories():
    """Adiciona categorias de exemplo"""
    categories = [
        {
            "id": str(uuid.uuid4()),
            "name": "Eletrônicos",
            "description": "Smartphones, laptops, tablets e acessórios eletrônicos",
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Roupas e Acessórios",
            "description": "Roupas masculinas e femininas, sapatos e acessórios",
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Casa e Decoração",
            "description": "Móveis, decoração e itens para casa",
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Livros",
            "description": "Livros físicos e digitais de todas as categorias",
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Esportes e Fitness",
            "description": "Equipamentos de exercício, roupas esportivas e acessórios",
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Beleza e Cuidados Pessoais",
            "description": "Cosméticos, perfumes e produtos de cuidados pessoais",
            "created_at": datetime.utcnow()
        }
    ]
    
    # Verificar se já existem categorias
    existing_count = await db.categories.count_documents({})
    if existing_count == 0:
        await db.categories.insert_many(categories)
        print(f"✅ {len(categories)} categorias adicionadas com sucesso!")
        return categories
    else:
        print(f"ℹ️  {existing_count} categorias já existem no banco")
        categories = await db.categories.find().to_list(100)
        return categories

async def seed_products(categories):
    """Adiciona produtos de exemplo"""
    
    # IDs das categorias
    eletronicos_id = next(c["id"] for c in categories if c["name"] == "Eletrônicos")
    roupas_id = next(c["id"] for c in categories if c["name"] == "Roupas e Acessórios")
    casa_id = next(c["id"] for c in categories if c["name"] == "Casa e Decoração")
    livros_id = next(c["id"] for c in categories if c["name"] == "Livros")
    esportes_id = next(c["id"] for c in categories if c["name"] == "Esportes e Fitness")
    beleza_id = next(c["id"] for c in categories if c["name"] == "Beleza e Cuidados Pessoais")
    
    products = [
        # Eletrônicos
        {
            "id": str(uuid.uuid4()),
            "name": "iPhone 15 Pro",
            "description": "Smartphone Apple iPhone 15 Pro com 128GB, câmera tripla e chip A17 Pro",
            "price": 8999.99,
            "category_id": eletronicos_id,
            "stock": 50,
            "image_url": "https://images.unsplash.com/photo-1678652197831-2d180705cd2c?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Samsung Galaxy S24",
            "description": "Smartphone Samsung Galaxy S24 com 256GB, câmera 50MP e tela Dynamic AMOLED",
            "price": 4999.90,
            "category_id": eletronicos_id,
            "stock": 30,
            "image_url": "https://images.unsplash.com/photo-1610945265064-0e34e5519bbf?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "MacBook Air M2",
            "description": "Laptop Apple MacBook Air com chip M2, 8GB RAM, 256GB SSD",
            "price": 12999.00,
            "category_id": eletronicos_id,
            "stock": 15,
            "image_url": "https://images.unsplash.com/photo-1541807084-5c52b6b3adef?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "AirPods Pro (3ª Geração)",
            "description": "Fones de ouvido sem fio Apple AirPods Pro com cancelamento de ruído",
            "price": 2499.90,
            "category_id": eletronicos_id,
            "stock": 100,
            "image_url": "https://images.unsplash.com/photo-1606220945770-b5b6c2c55bf1?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        
        # Roupas e Acessórios
        {
            "id": str(uuid.uuid4()),
            "name": "Camiseta Premium Cotton",
            "description": "Camiseta 100% algodão premium, corte moderno, várias cores disponíveis",
            "price": 89.90,
            "category_id": roupas_id,
            "stock": 200,
            "image_url": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Jeans Skinny Masculino",
            "description": "Calça jeans skinny masculina, tecido stretch, lavagem moderna",
            "price": 199.90,
            "category_id": roupas_id,
            "stock": 80,
            "image_url": "https://images.unsplash.com/photo-1542272604-787c3835535d?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Vestido Floral Feminino",
            "description": "Vestido floral feminino midi, tecido leve e confortável",
            "price": 159.90,
            "category_id": roupas_id,
            "stock": 60,
            "image_url": "https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Tênis Esportivo Unissex",
            "description": "Tênis esportivo confortável para corrida e academia",
            "price": 299.90,
            "category_id": roupas_id,
            "stock": 120,
            "image_url": "https://images.unsplash.com/photo-1549298916-b41d501d3772?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        
        # Casa e Decoração
        {
            "id": str(uuid.uuid4()),
            "name": "Sofá 3 Lugares",
            "description": "Sofá confortável para 3 lugares, tecido impermeável, várias cores",
            "price": 1899.90,
            "category_id": casa_id,
            "stock": 10,
            "image_url": "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Mesa de Centro Moderna",
            "description": "Mesa de centro com design moderno, tampo de vidro temperado",
            "price": 599.90,
            "category_id": casa_id,
            "stock": 25,
            "image_url": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        
        # Livros
        {
            "id": str(uuid.uuid4()),
            "name": "Dom Casmurro - Machado de Assis",
            "description": "Clássico da literatura brasileira, edição especial com capa dura",
            "price": 45.90,
            "category_id": livros_id,
            "stock": 100,
            "image_url": "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "O Pequeno Príncipe",
            "description": "Livro infantil clássico de Antoine de Saint-Exupéry",
            "price": 29.90,
            "category_id": livros_id,
            "stock": 150,
            "image_url": "https://images.unsplash.com/photo-1481627834876-b7833e8f5570?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        
        # Esportes e Fitness
        {
            "id": str(uuid.uuid4()),
            "name": "Conjunto de Halteres",
            "description": "Conjunto de halteres ajustáveis de 2kg a 10kg para exercícios em casa",
            "price": 399.90,
            "category_id": esportes_id,
            "stock": 40,
            "image_url": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Tapete de Yoga Premium",
            "description": "Tapete de yoga antiderrapante, 6mm de espessura, com bolsa para transporte",
            "price": 149.90,
            "category_id": esportes_id,
            "stock": 80,
            "image_url": "https://images.unsplash.com/photo-1544367567-0f2fcb009e0b?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        
        # Beleza e Cuidados Pessoais
        {
            "id": str(uuid.uuid4()),
            "name": "Kit Skincare Completo",
            "description": "Kit completo para cuidados com a pele: limpador, tônico, hidratante e protetor solar",
            "price": 299.90,
            "category_id": beleza_id,
            "stock": 70,
            "image_url": "https://images.unsplash.com/photo-1556228720-195a672e8a03?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Perfume Unissex 100ml",
            "description": "Perfume unissex com fragrância marcante e duradoura",
            "price": 199.90,
            "category_id": beleza_id,
            "stock": 90,
            "image_url": "https://images.unsplash.com/photo-1541643600914-78b084683601?w=400",
            "active": True,
            "created_at": datetime.utcnow()
        }
    ]
    
    # Verificar se já existem produtos
    existing_count = await db.products.count_documents({})
    if existing_count == 0:
        await db.products.insert_many(products)
        print(f"✅ {len(products)} produtos adicionados com sucesso!")
    else:
        print(f"ℹ️  {existing_count} produtos já existem no banco")

async def main():
    print("🚀 Inicializando banco de dados com dados de exemplo...")
    
    try:
        # Seed categories first
        categories = await seed_categories()
        
        # Then seed products
        await seed_products(categories)
        
        print("✅ Dados de exemplo adicionados com sucesso!")
        print("\n📋 Resumo:")
        print(f"   • Categorias: {await db.categories.count_documents({})}")
        print(f"   • Produtos: {await db.products.count_documents({})}")
        print(f"   • Usuários: {await db.users.count_documents({})}")
        
    except Exception as e:
        print(f"❌ Erro ao inicializar dados: {str(e)}")
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(main())