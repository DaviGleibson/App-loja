import React, { useState, useEffect, createContext, useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate, Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Context for authentication
const AuthContext = createContext();

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUserProfile();
    } else {
      setLoading(false);
    }
  }, []);

  const fetchUserProfile = async () => {
    try {
      const response = await axios.get(`${API}/me`);
      setUser(response.data);
    } catch (error) {
      localStorage.removeItem('token');
      delete axios.defaults.headers.common['Authorization'];
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password) => {
    try {
      const response = await axios.post(`${API}/login`, { email, password });
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      setUser(userData);
      
      return true;
    } catch (error) {
      throw new Error(error.response?.data?.detail || 'Erro no login');
    }
  };

  const register = async (name, email, password) => {
    try {
      const response = await axios.post(`${API}/register`, { name, email, password });
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      setUser(userData);
      
      return true;
    } catch (error) {
      throw new Error(error.response?.data?.detail || 'Erro no cadastro');
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

// Context for cart
const CartContext = createContext();

const CartProvider = ({ children }) => {
  const [cart, setCart] = useState([]);
  const [loading, setLoading] = useState(false);
  const { user } = useAuth();

  useEffect(() => {
    if (user) {
      fetchCart();
    }
  }, [user]);

  const fetchCart = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/cart`);
      setCart(response.data);
    } catch (error) {
      console.error('Erro ao buscar carrinho:', error);
    } finally {
      setLoading(false);
    }
  };

  const addToCart = async (productId, quantity = 1) => {
    try {
      await axios.post(`${API}/cart/add`, {
        product_id: productId,
        quantity: quantity
      });
      fetchCart();
    } catch (error) {
      console.error('Erro ao adicionar ao carrinho:', error);
      throw error;
    }
  };

  const removeFromCart = async (productId) => {
    try {
      await axios.delete(`${API}/cart/remove/${productId}`);
      fetchCart();
    } catch (error) {
      console.error('Erro ao remover do carrinho:', error);
    }
  };

  const clearCart = async () => {
    try {
      await axios.delete(`${API}/cart/clear`);
      setCart([]);
    } catch (error) {
      console.error('Erro ao limpar carrinho:', error);
    }
  };

  const getTotalItems = () => {
    return cart.reduce((total, item) => total + item.quantity, 0);
  };

  const getTotalPrice = () => {
    return cart.reduce((total, item) => total + (item.product.price * item.quantity), 0);
  };

  return (
    <CartContext.Provider value={{
      cart,
      loading,
      addToCart,
      removeFromCart,
      clearCart,
      getTotalItems,
      getTotalPrice,
      fetchCart
    }}>
      {children}
    </CartContext.Provider>
  );
};

const useCart = () => {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error('useCart must be used within CartProvider');
  }
  return context;
};

// Header Component
const Header = () => {
  const { user, logout } = useAuth();
  const { getTotalItems } = useCart();
  const navigate = useNavigate();

  return (
    <header className="header">
      <div className="container">
        <Link to="/" className="logo">
          <h1>🛍️ Loja Online</h1>
        </Link>
        
        <nav className="nav">
          <Link to="/products" className="nav-link">Produtos</Link>
          {user && (
            <>
              <Link to="/cart" className="nav-link cart-link">
                Carrinho ({getTotalItems()})
              </Link>
              <Link to="/orders" className="nav-link">Meus Pedidos</Link>
              {user.is_admin && (
                <Link to="/admin" className="nav-link admin-link">Admin</Link>
              )}
            </>
          )}
        </nav>

        <div className="auth-section">
          {user ? (
            <div className="user-menu">
              <span>Olá, {user.name}</span>
              <button onClick={logout} className="btn btn-outline">Sair</button>
            </div>
          ) : (
            <div className="auth-buttons">
              <button onClick={() => navigate('/login')} className="btn btn-outline">
                Entrar
              </button>
              <button onClick={() => navigate('/register')} className="btn btn-primary">
                Cadastrar
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

// Home Component
const Home = () => {
  const [featuredProducts, setFeaturedProducts] = useState([]);
  const [categories, setCategories] = useState([]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [productsRes, categoriesRes] = await Promise.all([
          axios.get(`${API}/products`),
          axios.get(`${API}/categories`)
        ]);
        
        setFeaturedProducts(productsRes.data.slice(0, 6));
        setCategories(categoriesRes.data);
      } catch (error) {
        console.error('Erro ao buscar dados:', error);
      }
    };

    fetchData();
  }, []);

  return (
    <div className="home">
      <section className="hero">
        <div className="container">
          <h2>Bem-vindo à nossa Loja Online</h2>
          <p>Encontre os melhores produtos com os melhores preços</p>
          <Link to="/products" className="btn btn-primary btn-large">
            Ver Produtos
          </Link>
        </div>
      </section>

      {categories.length > 0 && (
        <section className="categories">
          <div className="container">
            <h3>Categorias</h3>
            <div className="categories-grid">
              {categories.map(category => (
                <Link 
                  key={category.id} 
                  to={`/products?category=${category.id}`}
                  className="category-card"
                >
                  <h4>{category.name}</h4>
                  {category.description && <p>{category.description}</p>}
                </Link>
              ))}
            </div>
          </div>
        </section>
      )}

      {featuredProducts.length > 0 && (
        <section className="featured-products">
          <div className="container">
            <h3>Produtos em Destaque</h3>
            <div className="products-grid">
              {featuredProducts.map(product => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          </div>
        </section>
      )}
    </div>
  );
};

// Product Card Component
const ProductCard = ({ product }) => {
  const { addToCart } = useCart();
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);

  const handleAddToCart = async () => {
    if (!user) {
      alert('Faça login para adicionar produtos ao carrinho');
      return;
    }

    try {
      setLoading(true);
      await addToCart(product.id);
      alert('Produto adicionado ao carrinho!');
    } catch (error) {
      alert('Erro ao adicionar produto ao carrinho');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="product-card">
      {product.image_url && (
        <img src={product.image_url} alt={product.name} className="product-image" />
      )}
      <div className="product-info">
        <h4>{product.name}</h4>
        <p className="product-description">{product.description}</p>
        <div className="product-price">R$ {product.price.toFixed(2)}</div>
        <div className="product-stock">Estoque: {product.stock}</div>
        <button 
          onClick={handleAddToCart}
          disabled={loading || product.stock === 0}
          className="btn btn-primary"
        >
          {loading ? 'Adicionando...' : 'Adicionar ao Carrinho'}
        </button>
      </div>
    </div>
  );
};

// Products Page
const Products = () => {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchCategories();
  }, []);

  useEffect(() => {
    fetchProducts();
  }, [selectedCategory]);

  const fetchCategories = async () => {
    try {
      const response = await axios.get(`${API}/categories`);
      setCategories(response.data);
    } catch (error) {
      console.error('Erro ao buscar categorias:', error);
    }
  };

  const fetchProducts = async () => {
    try {
      setLoading(true);
      const params = selectedCategory ? { category_id: selectedCategory } : {};
      const response = await axios.get(`${API}/products`, { params });
      setProducts(response.data);
    } catch (error) {
      console.error('Erro ao buscar produtos:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="products-page">
      <div className="container">
        <h2>Produtos</h2>
        
        <div className="filters">
          <select 
            value={selectedCategory} 
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="category-filter"
          >
            <option value="">Todas as categorias</option>
            {categories.map(category => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </div>

        {loading ? (
          <div className="loading">Carregando produtos...</div>
        ) : (
          <div className="products-grid">
            {products.map(product => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// Cart Page
const Cart = () => {
  const { cart, removeFromCart, getTotalPrice, loading } = useCart();
  const navigate = useNavigate();

  const handleCheckout = async () => {
    try {
      const response = await axios.post(`${API}/orders`);
      alert('Pedido criado com sucesso!');
      navigate('/orders');
    } catch (error) {
      alert('Erro ao criar pedido: ' + error.response?.data?.detail);
    }
  };

  if (loading) {
    return <div className="loading">Carregando carrinho...</div>;
  }

  return (
    <div className="cart-page">
      <div className="container">
        <h2>Meu Carrinho</h2>
        
        {cart.length === 0 ? (
          <div className="empty-cart">
            <p>Seu carrinho está vazio</p>
            <Link to="/products" className="btn btn-primary">
              Continuar Comprando
            </Link>
          </div>
        ) : (
          <>
            <div className="cart-items">
              {cart.map(item => (
                <div key={item.product.id} className="cart-item">
                  <div className="item-info">
                    <h4>{item.product.name}</h4>
                    <p>Quantidade: {item.quantity}</p>
                    <p>Preço unitário: R$ {item.product.price.toFixed(2)}</p>
                    <p>Subtotal: R$ {(item.product.price * item.quantity).toFixed(2)}</p>
                  </div>
                  <button 
                    onClick={() => removeFromCart(item.product.id)}
                    className="btn btn-danger"
                  >
                    Remover
                  </button>
                </div>
              ))}
            </div>
            
            <div className="cart-summary">
              <h3>Total: R$ {getTotalPrice().toFixed(2)}</h3>
              <button onClick={handleCheckout} className="btn btn-primary btn-large">
                Finalizar Pedido
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

// Login Component
const Login = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      await login(email, password);
      navigate('/');
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="container">
        <div className="auth-form">
          <h2>Entrar</h2>
          {error && <div className="error">{error}</div>}
          <form onSubmit={handleSubmit}>
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <input
              type="password"
              placeholder="Senha"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            <button type="submit" disabled={loading} className="btn btn-primary">
              {loading ? 'Entrando...' : 'Entrar'}
            </button>
          </form>
          <p>
            Não tem conta? <Link to="/register">Cadastre-se</Link>
          </p>
        </div>
      </div>
    </div>
  );
};

// Register Component
const Register = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      await register(name, email, password);
      navigate('/');
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="container">
        <div className="auth-form">
          <h2>Cadastrar</h2>
          {error && <div className="error">{error}</div>}
          <form onSubmit={handleSubmit}>
            <input
              type="text"
              placeholder="Nome"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <input
              type="password"
              placeholder="Senha"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            <button type="submit" disabled={loading} className="btn btn-primary">
              {loading ? 'Cadastrando...' : 'Cadastrar'}
            </button>
          </form>
          <p>
            Já tem conta? <Link to="/login">Entre</Link>
          </p>
        </div>
      </div>
    </div>
  );
};

// Orders Component
const Orders = () => {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchOrders();
  }, []);

  const fetchOrders = async () => {
    try {
      const response = await axios.get(`${API}/orders`);
      setOrders(response.data);
    } catch (error) {
      console.error('Erro ao buscar pedidos:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="loading">Carregando pedidos...</div>;
  }

  return (
    <div className="orders-page">
      <div className="container">
        <h2>Meus Pedidos</h2>
        
        {orders.length === 0 ? (
          <p>Você ainda não fez nenhum pedido.</p>
        ) : (
          <div className="orders-list">
            {orders.map(order => (
              <div key={order.id} className="order-item">
                <h4>Pedido #{order.id.slice(-8)}</h4>
                <p>Data: {new Date(order.created_at).toLocaleDateString()}</p>
                <p>Status: {order.status}</p>
                <p>Total: R$ {order.total.toFixed(2)}</p>
                <div className="order-items">
                  {order.items.map((item, index) => (
                    <div key={index} className="order-product">
                      {item.name} (Qtd: {item.quantity}) - R$ {item.total.toFixed(2)}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// Admin Components
const Admin = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState('products');

  if (!user?.is_admin) {
    return <Navigate to="/" replace />;
  }

  return (
    <div className="admin-page">
      <div className="container">
        <h2>Painel Administrativo</h2>
        
        <div className="admin-tabs">
          <button 
            className={activeTab === 'products' ? 'active' : ''} 
            onClick={() => setActiveTab('products')}
          >
            Produtos
          </button>
          <button 
            className={activeTab === 'categories' ? 'active' : ''} 
            onClick={() => setActiveTab('categories')}
          >
            Categorias
          </button>
          <button 
            className={activeTab === 'orders' ? 'active' : ''} 
            onClick={() => setActiveTab('orders')}
          >
            Pedidos
          </button>
        </div>

        <div className="admin-content">
          {activeTab === 'products' && <AdminProducts />}
          {activeTab === 'categories' && <AdminCategories />}
          {activeTab === 'orders' && <AdminOrders />}
        </div>
      </div>
    </div>
  );
};

const AdminCategories = () => {
  const [categories, setCategories] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({ name: '', description: '' });

  useEffect(() => {
    fetchCategories();
  }, []);

  const fetchCategories = async () => {
    try {
      const response = await axios.get(`${API}/categories`);
      setCategories(response.data);
    } catch (error) {
      console.error('Erro ao buscar categorias:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/categories`, formData);
      setFormData({ name: '', description: '' });
      setShowForm(false);
      fetchCategories();
      alert('Categoria criada com sucesso!');
    } catch (error) {
      alert('Erro ao criar categoria');
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm('Tem certeza que deseja excluir esta categoria?')) {
      try {
        await axios.delete(`${API}/categories/${id}`);
        fetchCategories();
        alert('Categoria excluída com sucesso!');
      } catch (error) {
        alert('Erro ao excluir categoria');
      }
    }
  };

  return (
    <div className="admin-section">
      <div className="section-header">
        <h3>Gerenciar Categorias</h3>
        <button 
          onClick={() => setShowForm(true)} 
          className="btn btn-primary"
        >
          Nova Categoria
        </button>
      </div>

      {showForm && (
        <div className="modal">
          <div className="modal-content">
            <h4>Nova Categoria</h4>
            <form onSubmit={handleSubmit}>
              <input
                type="text"
                placeholder="Nome da categoria"
                value={formData.name}
                onChange={(e) => setFormData({...formData, name: e.target.value})}
                required
              />
              <textarea
                placeholder="Descrição"
                value={formData.description}
                onChange={(e) => setFormData({...formData, description: e.target.value})}
              />
              <div className="form-buttons">
                <button type="submit" className="btn btn-primary">Salvar</button>
                <button 
                  type="button" 
                  onClick={() => setShowForm(false)} 
                  className="btn btn-outline"
                >
                  Cancelar
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="categories-list">
        {categories.map(category => (
          <div key={category.id} className="admin-item">
            <div>
              <h4>{category.name}</h4>
              <p>{category.description}</p>
            </div>
            <button 
              onClick={() => handleDelete(category.id)}
              className="btn btn-danger"
            >
              Excluir
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};

const AdminProducts = () => {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    price: '',
    category_id: '',
    stock: '',
    image_url: ''
  });

  useEffect(() => {
    fetchProducts();
    fetchCategories();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
    } catch (error) {
      console.error('Erro ao buscar produtos:', error);
    }
  };

  const fetchCategories = async () => {
    try {
      const response = await axios.get(`${API}/categories`);
      setCategories(response.data);
    } catch (error) {
      console.error('Erro ao buscar categorias:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const data = {
        ...formData,
        price: parseFloat(formData.price),
        stock: parseInt(formData.stock)
      };

      if (editingProduct) {
        await axios.put(`${API}/products/${editingProduct.id}`, data);
        alert('Produto atualizado com sucesso!');
      } else {
        await axios.post(`${API}/products`, data);
        alert('Produto criado com sucesso!');
      }

      resetForm();
      fetchProducts();
    } catch (error) {
      alert('Erro ao salvar produto');
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      price: '',
      category_id: '',
      stock: '',
      image_url: ''
    });
    setShowForm(false);
    setEditingProduct(null);
  };

  const handleEdit = (product) => {
    setFormData({
      name: product.name,
      description: product.description,
      price: product.price.toString(),
      category_id: product.category_id,
      stock: product.stock.toString(),
      image_url: product.image_url || ''
    });
    setEditingProduct(product);
    setShowForm(true);
  };

  const handleDelete = async (id) => {
    if (window.confirm('Tem certeza que deseja excluir este produto?')) {
      try {
        await axios.delete(`${API}/products/${id}`);
        fetchProducts();
        alert('Produto excluído com sucesso!');
      } catch (error) {
        alert('Erro ao excluir produto');
      }
    }
  };

  return (
    <div className="admin-section">
      <div className="section-header">
        <h3>Gerenciar Produtos</h3>
        <button 
          onClick={() => setShowForm(true)} 
          className="btn btn-primary"
        >
          Novo Produto
        </button>
      </div>

      {showForm && (
        <div className="modal">
          <div className="modal-content">
            <h4>{editingProduct ? 'Editar Produto' : 'Novo Produto'}</h4>
            <form onSubmit={handleSubmit}>
              <input
                type="text"
                placeholder="Nome do produto"
                value={formData.name}
                onChange={(e) => setFormData({...formData, name: e.target.value})}
                required
              />
              <textarea
                placeholder="Descrição"
                value={formData.description}
                onChange={(e) => setFormData({...formData, description: e.target.value})}
                required
              />
              <input
                type="number"
                step="0.01"
                placeholder="Preço"
                value={formData.price}
                onChange={(e) => setFormData({...formData, price: e.target.value})}
                required
              />
              <select
                value={formData.category_id}
                onChange={(e) => setFormData({...formData, category_id: e.target.value})}
                required
              >
                <option value="">Selecione uma categoria</option>
                {categories.map(category => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
              <input
                type="number"
                placeholder="Estoque"
                value={formData.stock}
                onChange={(e) => setFormData({...formData, stock: e.target.value})}
                required
              />
              <input
                type="url"
                placeholder="URL da imagem (opcional)"
                value={formData.image_url}
                onChange={(e) => setFormData({...formData, image_url: e.target.value})}
              />
              <div className="form-buttons">
                <button type="submit" className="btn btn-primary">
                  {editingProduct ? 'Atualizar' : 'Salvar'}
                </button>
                <button 
                  type="button" 
                  onClick={resetForm} 
                  className="btn btn-outline"
                >
                  Cancelar
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="products-list">
        {products.map(product => (
          <div key={product.id} className="admin-item">
            <div>
              <h4>{product.name}</h4>
              <p>Preço: R$ {product.price.toFixed(2)}</p>
              <p>Estoque: {product.stock}</p>
            </div>
            <div className="item-actions">
              <button 
                onClick={() => handleEdit(product)}
                className="btn btn-outline"
              >
                Editar
              </button>
              <button 
                onClick={() => handleDelete(product.id)}
                className="btn btn-danger"
              >
                Excluir
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

const AdminOrders = () => {
  const [orders, setOrders] = useState([]);

  useEffect(() => {
    fetchOrders();
  }, []);

  const fetchOrders = async () => {
    try {
      const response = await axios.get(`${API}/admin/orders`);
      setOrders(response.data);
    } catch (error) {
      console.error('Erro ao buscar pedidos:', error);
    }
  };

  return (
    <div className="admin-section">
      <h3>Todos os Pedidos</h3>
      
      <div className="orders-list">
        {orders.map(order => (
          <div key={order.id} className="admin-item">
            <div>
              <h4>Pedido #{order.id.slice(-8)}</h4>
              <p>Data: {new Date(order.created_at).toLocaleDateString()}</p>
              <p>Status: {order.status}</p>
              <p>Total: R$ {order.total.toFixed(2)}</p>
              <p>Usuário: {order.user_id}</p>
            </div>
            <div className="order-items">
              {order.items.map((item, index) => (
                <div key={index} className="order-product">
                  {item.name} (Qtd: {item.quantity}) - R$ {item.total.toFixed(2)}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="loading">Carregando...</div>;
  }

  return user ? children : <Navigate to="/login" replace />;
};

// Main App Component
function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <CartProvider>
            <Header />
            <main className="main-content">
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/products" element={<Products />} />
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
                <Route path="/cart" element={
                  <ProtectedRoute>
                    <Cart />
                  </ProtectedRoute>
                } />
                <Route path="/orders" element={
                  <ProtectedRoute>
                    <Orders />
                  </ProtectedRoute>
                } />
                <Route path="/admin" element={
                  <ProtectedRoute>
                    <Admin />
                  </ProtectedRoute>
                } />
              </Routes>
            </main>
          </CartProvider>
        </AuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;