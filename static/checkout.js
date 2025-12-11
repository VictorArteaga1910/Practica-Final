// static/checkout.js

const cartItemsContainer = document.getElementById('cart-items');
const checkoutTotal = document.getElementById('checkout-total');
const checkoutContainer = document.getElementById('checkout-container');
const confirmation = document.getElementById('confirmation');

// Elementos de pago
const paypalSection = document.getElementById('paypal-section');
const cashSection = document.getElementById('cash-section');

// Recuperar carrito
let cart = JSON.parse(localStorage.getItem('cart')) || [];

function displayCart() {
  cartItemsContainer.innerHTML = '';
  let total = 0;

  if (cart.length === 0) {
    cartItemsContainer.innerHTML = '<p>Tu carrito está vacío 😕</p>';
    checkoutTotal.textContent = '0.00';
    // Ocultar opciones de pago si está vacío
    document.getElementById('paypal-button-container').style.display = 'none';
    return;
  }

  cart.forEach((item, index) => {
    total += item.price;
    const div = document.createElement('div');
    div.className = 'cart-item';
    div.innerHTML = `
      <img src="${item.image}" alt="${item.title}">
      <h4>${item.title}</h4>
      <p>$${item.price.toFixed(2)}</p>
      <button onclick="removeItem(${index})" style="background:crimson; color:white; border:none; padding:5px 10px; border-radius:5px;">❌</button>
    `;
    cartItemsContainer.appendChild(div);
  });

  checkoutTotal.textContent = total.toFixed(2);
  
  // Renderizar botón de PayPal inicial
  renderPayPalButton(total);
}

function removeItem(index) {
  cart.splice(index, 1);
  localStorage.setItem('cart', JSON.stringify(cart));
  location.reload();
}

// --- CAMBIO DE PESTAÑA (PayPal vs Efectivo) ---
window.togglePayment = function(method) {
    if (method === 'paypal') {
        paypalSection.classList.remove('hidden');
        cashSection.classList.add('hidden');
    } else {
        paypalSection.classList.add('hidden');
        cashSection.classList.remove('hidden');
    }
};

// --- CONFIRMAR PEDIDO EN EFECTIVO ---
window.processCashOrder = function() {
    // Usamos un ID falso para indicar que es efectivo
    const fakePaymentDetails = {
        id: 'PAGO_EFECTIVO',
        payer: { name: { given_name: 'Cliente (Efectivo)' } }
    };
    saveOrderInBackend(fakePaymentDetails);
};


// --- INTEGRACIÓN PAYPAL ---
function renderPayPalButton(totalAmount) {
  const container = document.getElementById('paypal-button-container');
  if (container) container.innerHTML = '';

  if (totalAmount <= 0) return;

  paypal.Buttons({
    fundingSource: paypal.FUNDING.PAYPAL,
    createOrder: function(data, actions) {
      return actions.order.create({
        purchase_units: [{
          amount: {
            currency_code: 'MXN', 
            value: totalAmount.toFixed(2)
          }
        }]
      });
    },
    onApprove: function(data, actions) {
      return actions.order.capture().then(function(details) {
        console.log('Pago PayPal completado');
        saveOrderInBackend(details);
      });
    }
  }).render('#paypal-button-container');
}

// --- GUARDAR EN PYTHON (SIRVE PARA AMBOS MÉTODOS) ---
async function saveOrderInBackend(paymentDetails) {
  try {
    const total = parseFloat(checkoutTotal.textContent);
    
    const response = await fetch('/api/save_order', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        items: cart,
        total: total,
        payment_id: paymentDetails.id 
      })
    });

    if (response.ok) {
      localStorage.removeItem('cart');
      checkoutContainer.classList.add('hidden');
      confirmation.classList.remove('hidden');
    } else {
      alert("Error al procesar el pedido.");
    }
  } catch (error) {
    console.error(error);
  }
}

// Inicializar
displayCart();