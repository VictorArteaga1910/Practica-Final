// ============================================================
// LocalShop - Tienda Virtual (Conectada a Flask)
// static/script.js
// ============================================================

// ----------------------------
// VARIABLES GLOBALES
// ----------------------------
let products = []; // Lista de productos
let cart = JSON.parse(localStorage.getItem('cart')) || []; // Carrito recuperado

// ----------------------------
// REFERENCIAS AL DOM
// ----------------------------
const productGrid = document.getElementById('product-grid');
const cartCount = document.getElementById('cart-count');
const cartTotal = document.getElementById('cart-total');
const categoryButtons = document.querySelectorAll('#categories button');
const checkoutButton = document.getElementById('checkout-btn');

// ============================================================
// 1️⃣ FUNCIÓN: Cargar productos desde TU API PYTHON (Flask)
// ============================================================
async function loadProducts() {
  try {
    // CAMBIO CLAVE: Petición a tu servidor local en lugar de FakeStoreAPI
    const res = await fetch('/api/products');
    
    if (!res.ok) throw new Error('Error de red al conectar con el servidor');

    products = await res.json();

    // Se muestran todos los productos por defecto
    displayProducts(products);
  } catch (error) {
    // En caso de error, se muestra un mensaje en pantalla
    productGrid.innerHTML = `<p>Error al cargar productos desde la base de datos 😢</p>`;
    console.error('Error:', error);
  }
}

// ============================================================
// 2️⃣ FUNCIÓN: Mostrar productos en la página
// ============================================================
function displayProducts(items) {
  productGrid.innerHTML = '';

  if (items.length === 0) {
    productGrid.innerHTML = '<p>No hay productos disponibles.</p>';
    return;
  }

  items.forEach(product => {
    const card = document.createElement('div');
    card.className = 'product-card';

    // Nota: Asegúrate de que las URLs de imagen en tu BD sean válidas
    card.innerHTML = `
      <img src="${product.image}" alt="${product.title}">
      <h4>${product.title}</h4>
      <p>$${product.price.toFixed(2)}</p>
      <button onclick="addToCart(${product.id})">Agregar</button>
    `;

    productGrid.appendChild(card);
  });
}

// ============================================================
// 3️⃣ FUNCIÓN: Agregar producto al carrito
// ============================================================
function addToCart(id) {
  const product = products.find(p => p.id === id);
  
  if (product) {
    cart.push(product);
    localStorage.setItem('cart', JSON.stringify(cart));
    updateCart();
    showToast("🛒 Producto agregado al carrito");
  }
}

// ============================================================
// 4️⃣ FUNCIÓN: Actualizar contador y total
// ============================================================
function updateCart() {
  cartCount.textContent = cart.length;
  const total = cart.reduce((sum, item) => sum + item.price, 0);
  cartTotal.textContent = total.toFixed(2);
}

// ============================================================
// 5️⃣ FUNCIÓN: Filtros por categoría
// ============================================================
categoryButtons.forEach(btn => {
  btn.addEventListener('click', () => {
    categoryButtons.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');

    const cat = btn.getAttribute('data-category');

    if (cat === 'all') {
      displayProducts(products);
    } else {
      const filtered = products.filter(p => p.category === cat);
      displayProducts(filtered);
    }
  });
});

// ============================================================
// 6️⃣ FUNCIÓN: Redirigir al checkout
// ============================================================
if (checkoutButton) {
  checkoutButton.addEventListener('click', () => {
    // IMPORTANTE: La barra '/' asegura que vaya a la ruta de Flask
    window.location.href = '/checkout.html';
  });
}

// ============================================================
// 7️⃣ FUNCIÓN: Mostrar notificación "toast"
// ============================================================
function showToast(message) {
  const toast = document.createElement('div');
  toast.textContent = message;
  
  // Estilos inline para asegurar que funcione sin editar CSS extra
  Object.assign(toast.style, {
    position: 'fixed',
    bottom: '30px',
    right: '30px',
    background: '#004d40',
    color: 'white',
    padding: '10px 20px',
    borderRadius: '8px',
    boxShadow: '0 2px 6px rgba(0,0,0,0.2)',
    zIndex: '1000',
    opacity: '0',
    transition: 'opacity 0.5s'
  });

  document.body.appendChild(toast);

  setTimeout(() => { toast.style.opacity = '1'; }, 100);

  setTimeout(() => {
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 500);
  }, 2000);
}

// ============================================================
// 8️⃣ INICIALIZACIÓN
// ============================================================
updateCart();
loadProducts();