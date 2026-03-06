let listings = [];

const form = document.getElementById('equipment-form');
const display = document.getElementById('equipment-display');
const countEl = document.getElementById('equipment-count');

function isLoggedIn() {
  try {
    return !!window.authManager?.isLoggedIn?.();
  } catch (_) {
    return false;
  }
}

function updateCount() {
  countEl.textContent = `${listings.length} Listing${listings.length !== 1 ? 's' : ''}`;
}

function render() {
  if (!listings.length) {
    display.innerHTML = `
      <div class="empty-state">
        <i class="fas fa-toolbox"></i>
        <p>No equipment listed yet.</p>
      </div>
    `;
    updateCount();
    return;
  }

  const canDelete = isLoggedIn();

  display.innerHTML = listings.map((it) => {
    const deleteBtn = (canDelete && it._id)
      ? `<button class="delete-btn" onclick="removeListing('${it._id}')"><i class="fas fa-trash"></i> Delete</button>`
      : '';

    return `
      <div class="listing-item">
        <div class="listing-header">
          <div>
            <div class="listing-title">${it.name}</div>
            <div class="listing-price">${it.price}</div>
          </div>
          ${deleteBtn}
        </div>
        <div class="listing-details">
          <div class="listing-detail"><i class="fas fa-user"></i> <span>Owner: ${it.ownerName}</span></div>
          <div class="listing-detail"><i class="fas fa-phone"></i> <span>${it.contact}</span></div>
          <div class="listing-detail"><i class="fas fa-map-marker-alt"></i> <span>${it.location}</span></div>
          <div class="listing-detail"><i class="fas fa-clock"></i> <span>Listed: ${it.created_at ? new Date(it.created_at).toLocaleDateString() : new Date().toLocaleDateString()}</span></div>
        </div>
      </div>
    `;
  }).join('');

  updateCount();
}

async function load() {
  try {
    const resp = await fetch('/api/equipment/listings', { credentials: 'same-origin' });
    const data = await resp.json();
    if (resp.ok && data && Array.isArray(data.items)) {
      listings = data.items;
      render();
    }
  } catch (e) {
    console.warn('Failed to load equipment listings:', e);
  }
}

async function createListing(payload) {
  const resp = await fetch('/api/equipment/listings', {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.message || 'Failed to add listing');
  return data.item;
}

async function deleteListing(id) {
  const resp = await fetch(`/api/equipment/listings/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    credentials: 'same-origin'
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.message || 'Failed to delete listing');
}

window.removeListing = async (id) => {
  try {
    await deleteListing(id);
    await load();
  } catch (e) {
    alert(e.message || 'Delete failed');
  }
};

form.addEventListener('submit', async (e) => {
  e.preventDefault();

  const payload = {
    ownerName: document.getElementById('owner-name').value.trim(),
    contact: document.getElementById('owner-contact').value.trim(),
    name: document.getElementById('equipment-name').value.trim(),
    location: document.getElementById('equipment-location').value.trim(),
    price: document.getElementById('equipment-price').value.trim(),
  };

  if (!payload.ownerName || !payload.contact || !payload.name || !payload.location || !payload.price) return;

  try {
    await createListing(payload);
    form.reset();
    await load();
  } catch (e) {
    alert(e.message || 'Failed to add listing');
  }
});

// Disable form for General users
document.addEventListener('DOMContentLoaded', async () => {
  const ok = await window.requireAuth();
  if (!ok) return;

  load();
});
