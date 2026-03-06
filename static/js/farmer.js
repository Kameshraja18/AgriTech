let products = [];
let requests = [];

// DOM elements
const tabButtons = document.querySelectorAll(".tab-button");
const sections = document.querySelectorAll(".section");
const productForm = document.getElementById("product-form");
const buyForm = document.getElementById("buy-form");
const productDisplay = document.getElementById("product-display");
const buyRequestDisplay = document.getElementById("buy-request-display");
const productCount = document.getElementById("product-count");
const requestCount = document.getElementById("request-count");

// Tab switching functionality
tabButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const sectionId = button.dataset.section;

    tabButtons.forEach((btn) => btn.classList.remove("active"));
    button.classList.add("active");

    sections.forEach((section) => section.classList.remove("active"));
    document.getElementById(`${sectionId}-section`).classList.add("active");
  });
});

// Utility functions
function showSuccessMessage(container, message) {
  const existingMessage = container.querySelector(".success-message");
  if (existingMessage) {
    existingMessage.remove();
  }

  const successDiv = document.createElement("div");
  successDiv.className = "success-message";
  successDiv.innerHTML = `
                <i class="fas fa-check-circle"></i>
                <span>${message}</span>
            `;

  container.insertBefore(successDiv, container.firstChild);

  setTimeout(() => {
    successDiv.remove();
  }, 3000);
}

function updateProductCount() {
  productCount.textContent = `${products.length} Product${
    products.length !== 1 ? "s" : ""
  }`;
}

function updateRequestCount() {
  requestCount.textContent = `${requests.length} Request${
    requests.length !== 1 ? "s" : ""
  }`;
}

function getCurrentRole() {
  try {
    const u = window.authManager?.getCurrentUser?.();
    return (u?.role || '').toString().toLowerCase();
  } catch (_) {
    return '';
  }
}

function isCommunicationUser() {
  return true;
}

async function loadProductsFromServer() {
  try {
    const resp = await fetch('/api/market/products', { credentials: 'same-origin' });
    const data = await resp.json();
    if (resp.ok && data && Array.isArray(data.items)) {
      products = data.items;
      renderProducts();
    }
  } catch (e) {
    console.warn('Failed to load products:', e);
  }
}

async function createProductOnServer(product) {
  const resp = await fetch('/api/market/products', {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(product)
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.message || 'Failed to create product');
  return data.item;
}

async function deleteProductOnServer(id) {
  const resp = await fetch(`/api/market/products/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    credentials: 'same-origin'
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.message || 'Failed to delete product');
}

function createProductItem(product, index) {
  const canDelete = isCommunicationUser() && !!product._id;
  const deleteBtn = canDelete
  ? `<button class="delete-btn" onclick="removeProduct('${product._id}')">
      <i class="fas fa-trash"></i> Delete
    </button>`
  : '';

  return `
                <div class="listing-item">
                    <div class="listing-header">
                        <div>
                            <div class="listing-title">${product.name}</div>
                            <div class="listing-price">${product.price}</div>
                        </div>
            ${deleteBtn}
                    </div>
                    <div class="listing-details">
                        <div class="listing-detail">
                            <i class="fas fa-user"></i>
                            <span>Seller: ${product.sellerName}</span>
                        </div>
                        <div class="listing-detail">
                            <i class="fas fa-phone"></i>
                            <span>${product.contact}</span>
                        </div>
                        <div class="listing-detail">
                            <i class="fas fa-weight"></i>
                            <span>Quantity: ${product.quantity}</span>
                        </div>
                        <div class="listing-detail">
                            <i class="fas fa-clock"></i>
                          <span>Listed: ${product.created_at ? new Date(product.created_at).toLocaleDateString() : new Date().toLocaleDateString()}</span>
                        </div>
                    </div>
                </div>
            `;
}

function createRequestItem(request, index) {
  return `
                <div class="listing-item">
                    <div class="listing-header">
                        <div>
                            <div class="listing-title">Looking for: ${
                              request.productName
                            }</div>
                        </div>
                        <button class="delete-btn" onclick="removeRequest(${index})">
                            <i class="fas fa-trash"></i> Delete
                        </button>
                    </div>
                    <div class="listing-details">
                        <div class="listing-detail">
                            <i class="fas fa-user"></i>
                            <span>Buyer: ${request.buyerName}</span>
                        </div>
                        <div class="listing-detail">
                            <i class="fas fa-phone"></i>
                            <span>${request.contact}</span>
                        </div>
                        <div class="listing-detail">
                            <i class="fas fa-weight"></i>
                            <span>Needed: ${request.quantity}</span>
                        </div>
                        <div class="listing-detail">
                            <i class="fas fa-clock"></i>
                            <span>Requested: ${new Date().toLocaleDateString()}</span>
                        </div>
                    </div>
                </div>
            `;
}

function renderProducts() {
  if (products.length === 0) {
    productDisplay.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-box-open"></i>
                        <p>No products listed yet. Add your first product!</p>
                    </div>
                `;
  } else {
    productDisplay.innerHTML = products
      .map((product, index) => createProductItem(product, index))
      .join("");
  }
  updateProductCount();
}

function renderRequests() {
  if (requests.length === 0) {
    buyRequestDisplay.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-clipboard-list"></i>
                        <p>No buy requests yet. Submit your first request!</p>
                    </div>
                `;
  } else {
    buyRequestDisplay.innerHTML = requests
      .map((request, index) => createRequestItem(request, index))
      .join("");
  }
  updateRequestCount();
}

// Global functions for delete buttons
window.removeProduct = async function (idOrIndex) {
  const id = String(idOrIndex);
  if (id && id !== 'undefined' && id !== 'null' && !/^[0-9]+$/.test(id)) {
    try {
      await deleteProductOnServer(id);
      await loadProductsFromServer();
      showSuccessMessage(productDisplay, "Product removed successfully!");
      return;
    } catch (err) {
      showSuccessMessage(productDisplay, err.message || "Failed to remove product");
      return;
    }
  }

  // local fallback
  const idx = parseInt(id, 10);
  if (!Number.isNaN(idx)) {
    products.splice(idx, 1);
    renderProducts();
    showSuccessMessage(productDisplay, "Product removed successfully! (local)");
  }
};

window.removeRequest = function (index) {
  requests.splice(index, 1);
  renderRequests();
  showSuccessMessage(buyRequestDisplay, "Request removed successfully!");
};

// Form submissions
productForm.addEventListener("submit", async function (e) {
  e.preventDefault();

  const product = {
    sellerName: document.getElementById("seller-name").value.trim(),
    contact: document.getElementById("seller-contact").value.trim(),
    name: document.getElementById("product-name").value.trim(),
    quantity: document.getElementById("product-quantity").value.trim(),
    price: document.getElementById("product-price").value.trim(),
  };

  if (Object.values(product).every((value) => value)) {
    try {
      await createProductOnServer(product);
      await loadProductsFromServer();
      productForm.reset();
      showSuccessMessage(productDisplay, "Product listed successfully!");
    } catch (err) {
      showSuccessMessage(productDisplay, err.message || "Failed to list product");
    }
  }
});

buyForm.addEventListener("submit", function (e) {
  e.preventDefault();

  const request = {
    buyerName: document.getElementById("buyer-name").value.trim(),
    contact: document.getElementById("buyer-contact").value.trim(),
    productName: document.getElementById("buy-product-name").value.trim(),
    quantity: document.getElementById("buy-product-quantity").value.trim(),
  };

  if (Object.values(request).every((value) => value)) {
    requests.push(request);
    renderRequests();
    buyForm.reset();
    showSuccessMessage(
      buyRequestDisplay,
      "Buy request submitted successfully!"
    );
  }
});

// Initialize
renderProducts();
renderRequests();

// Load updates from server
loadProductsFromServer();

// Lock down listing UI for General users
document.addEventListener('DOMContentLoaded', () => {
  if (!isCommunicationUser()) {
    const submitBtn = productForm.querySelector('button[type="submit"]');
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.style.opacity = '0.6';
      submitBtn.title = 'Communication account required to list products';
    }
    productForm.querySelectorAll('input').forEach(inp => {
      inp.disabled = true;
      inp.style.opacity = '0.7';
    });
  }
});
