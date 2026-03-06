// Authentication System for Farm Sage
class AuthManager {
  constructor() {
    // Demo fallback (legacy)
    this.users = this.loadUsers();
    this.currentUser = this.getCurrentUser();

    // Attempt to sync session from server cookies on load
    this.refreshProfile().catch(() => { /* ignore */ });
  }

  // -----------------------------
  // Server-backed auth (preferred)
  // -----------------------------

  async requestJSON(url, options = {}) {
    const resp = await fetch(url, {
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {})
      },
      ...options
    });

    let data = {};
    try {
      data = await resp.json();
    } catch (_) {
      data = {};
    }
    return { ok: resp.ok, status: resp.status, data };
  }

  normalizeRole(role) {
    const r = (role || '').toString().trim().toLowerCase();
    // Map older UI roles to new roles
    if (r === 'farmer') return 'general';
    return r || 'general';
  }

  async refreshProfile() {
    const out = await this.requestJSON('/api/auth/profile', { method: 'GET' });
    if (!out.ok) {
      // If cookie session expired, clear local session
      // (but don't delete demo users)
      if (out.status === 401 || out.status === 403) {
        try { localStorage.removeItem('farmassist_current_user'); } catch (_) {}
        this.currentUser = null;
      }
      return { success: false, message: out.data?.message || 'Not authenticated' };
    }

    const user = out.data || {};
    const userSession = {
      id: user._id || user.id,
      email: user.email,
      fullname: user.username || user.fullname || user.email,
      role: this.normalizeRole(user.role),
      loginTime: new Date().toISOString()
    };

    try {
      localStorage.setItem('farmassist_current_user', JSON.stringify(userSession));
    } catch (_) {}
    this.currentUser = userSession;
    return { success: true, user: userSession };
  }

  // Load users from localStorage
  loadUsers() {
    try {
      const users = localStorage.getItem('farmassist_users');
      return users ? JSON.parse(users) : [];
    } catch (error) {
      console.error('Error loading users:', error);
      return [];
    }
  }

  // Save users to localStorage
  saveUsers() {
    try {
      localStorage.setItem('farmassist_users', JSON.stringify(this.users));
    } catch (error) {
      console.error('Error saving users:', error);
    }
  }

  // Simple password hashing (in production, use proper bcrypt)
  hashPassword(password) {
    // Simple hash function for demo - in production use proper bcrypt
    let hash = 0;
    for (let i = 0; i < password.length; i++) {
      const char = password.charCodeAt(i);
      hash = ((hash << 5) - hash) + char;
      hash = hash & hash; // Convert to 32-bit integer
    }
    return hash.toString();
  }

  // Validate email format
  validateEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  }

  // Validate password strength
  validatePassword(password) {
    if (password.length < 8) {
      return { valid: false, message: 'Password must be at least 8 characters long' };
    }
    if (!/[a-z]/.test(password)) {
      return { valid: false, message: 'Password must contain at least one lowercase letter' };
    }
    if (!/[A-Z]/.test(password)) {
      return { valid: false, message: 'Password must contain at least one uppercase letter' };
    }
    if (!/\d/.test(password)) {
      return { valid: false, message: 'Password must contain at least one number' };
    }
    return { valid: true, message: 'Password is strong' };
  }

  // Register new user
  async register(userData) {
    const { role, fullname, email, password } = userData;
    const effectiveRole = this.normalizeRole(role || 'general');

    // Validate input
    if (!fullname || !email || !password) {
      return { success: false, message: 'All fields are required' };
    }

    if (!this.validateEmail(email)) {
      return { success: false, message: 'Please enter a valid email address' };
    }

    const passwordValidation = this.validatePassword(password);
    if (!passwordValidation.valid) {
      return { success: false, message: passwordValidation.message };
    }

    // Prefer backend registration
    try {
      const out = await this.requestJSON('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          username: fullname.trim(),
          email: email.toLowerCase().trim(),
          password,
          role: effectiveRole
        })
      });

      if (out.ok) {
        return { success: true, message: 'Account created successfully!' };
      }

      // If backend failed, fall back to demo localStorage users
      console.warn('Backend register failed, falling back to demo auth:', out);
    } catch (e) {
      console.warn('Backend register error, falling back to demo auth:', e);
    }

    // Demo fallback
    const existingUser = this.users.find(user => user.email.toLowerCase() === email.toLowerCase());
    if (existingUser) {
      return { success: false, message: 'An account with this email already exists' };
    }
    const newUser = {
      id: Date.now().toString(),
      role: effectiveRole,
      fullname: fullname.trim(),
      email: email.toLowerCase().trim(),
      password: this.hashPassword(password),
      createdAt: new Date().toISOString(),
      isActive: true
    };
    this.users.push(newUser);
    this.saveUsers();
    return { success: true, message: 'Account created successfully! (demo)', user: newUser };
  }

  // Login user
  async login(email, password) {
    if (!email || !password) {
      return { success: false, message: 'Email and password are required' };
    }

    if (!this.validateEmail(email)) {
      return { success: false, message: 'Please enter a valid email address' };
    }

    // Prefer backend login (sets httpOnly cookies)
    try {
      const out = await this.requestJSON('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email: email.toLowerCase().trim(), password })
      });
      if (out.ok) {
        // Store access token for convenience (not required when cookies exist)
        if (out.data?.accessToken) {
          try { localStorage.setItem('fa_access_token', out.data.accessToken); } catch (_) {}
        }
        // Sync profile to get role and keep UI consistent
        await this.refreshProfile();
        return { success: true, message: 'Login successful!', user: this.currentUser };
      }
      console.warn('Backend login failed, falling back to demo auth:', out);
    } catch (e) {
      console.warn('Backend login error, falling back to demo auth:', e);
    }

    // Demo fallback
    const user = this.users.find(u => u.email.toLowerCase() === email.toLowerCase());
    if (!user) {
      return { success: false, message: 'Invalid email or password' };
    }
    const hashedPassword = this.hashPassword(password);
    if (user.password !== hashedPassword) {
      return { success: false, message: 'Invalid email or password' };
    }
    if (!user.isActive) {
      return { success: false, message: 'Account is deactivated. Please contact support.' };
    }
    user.lastLogin = new Date().toISOString();
    this.saveUsers();
    this.setCurrentUser(user);
    return { success: true, message: 'Login successful! (demo)', user: user };
  }

  // Set current user session
  setCurrentUser(user) {
    try {
      const userSession = {
        id: user.id,
        email: user.email,
        fullname: user.fullname,
        role: user.role,
        loginTime: new Date().toISOString()
      };
      localStorage.setItem('farmassist_current_user', JSON.stringify(userSession));
      this.currentUser = userSession;
    } catch (error) {
      console.error('Error setting current user:', error);
    }
  }

  // Get current user session
  getCurrentUser() {
    try {
      const user = localStorage.getItem('farmassist_current_user');
      return user ? JSON.parse(user) : null;
    } catch (error) {
      console.error('Error getting current user:', error);
      return null;
    }
  }

  // Check if user is logged in
  isLoggedIn() {
    return this.currentUser !== null;
  }

  // Logout user
  async logout() {
    try {
      try {
        await fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' });
      } catch (_) {
        // ignore
      }

      localStorage.removeItem('farmassist_current_user');
      localStorage.removeItem('fa_access_token');
      this.currentUser = null;
      return { success: true, message: 'Logged out successfully' };
    } catch (error) {
      console.error('Error during logout:', error);
      return { success: false, message: 'Error during logout' };
    }
  }

  hasRole(roles = []) {
    // Account types removed: any logged-in user can access features.
    return true;
  }

  // Get user by email
  getUserByEmail(email) {
    return this.users.find(user => user.email.toLowerCase() === email.toLowerCase());
  }

  // Update user profile
  updateUser(userId, updates) {
    const userIndex = this.users.findIndex(user => user.id === userId);
    if (userIndex === -1) {
      return { success: false, message: 'User not found' };
    }

    // Update user data
    this.users[userIndex] = { ...this.users[userIndex], ...updates, updatedAt: new Date().toISOString() };
    this.saveUsers();

    // Update current session if it's the same user
    if (this.currentUser && this.currentUser.id === userId) {
      this.setCurrentUser(this.users[userIndex]);
    }

    return { success: true, message: 'Profile updated successfully', user: this.users[userIndex] };
  }

  // Get all users (admin function)
  getAllUsers() {
    return this.users.map(user => ({
      id: user.id,
      role: user.role,
      fullname: user.fullname,
      email: user.email,
      createdAt: user.createdAt,
      lastLogin: user.lastLogin,
      isActive: user.isActive
    }));
  }

  // Delete user account
  deleteUser(userId) {
    const userIndex = this.users.findIndex(user => user.id === userId);
    if (userIndex === -1) {
      return { success: false, message: 'User not found' };
    }

    this.users.splice(userIndex, 1);
    this.saveUsers();

    // Logout if current user is deleted
    if (this.currentUser && this.currentUser.id === userId) {
      this.logout();
    }

    return { success: true, message: 'Account deleted successfully' };
  }

  // Change password
  changePassword(userId, currentPassword, newPassword) {
    const user = this.users.find(u => u.id === userId);
    if (!user) {
      return { success: false, message: 'User not found' };
    }

    // Verify current password
    const hashedCurrentPassword = this.hashPassword(currentPassword);
    if (user.password !== hashedCurrentPassword) {
      return { success: false, message: 'Current password is incorrect' };
    }

    // Validate new password
    const passwordValidation = this.validatePassword(newPassword);
    if (!passwordValidation.valid) {
      return { success: false, message: passwordValidation.message };
    }

    // Update password
    user.password = this.hashPassword(newPassword);
    user.updatedAt = new Date().toISOString();
    this.saveUsers();

    return { success: true, message: 'Password changed successfully' };
  }

  // Reset password (simplified - in production, use email verification)
  resetPassword(email) {
    const user = this.users.find(u => u.email.toLowerCase() === email.toLowerCase());
    if (!user) {
      return { success: false, message: 'No account found with this email address' };
    }

    // Generate temporary password
    const tempPassword = Math.random().toString(36).slice(-8);
    user.password = this.hashPassword(tempPassword);
    user.updatedAt = new Date().toISOString();
    this.saveUsers();

    // In production, send this via email
    return {
      success: true,
      message: 'Password reset successfully',
      tempPassword: tempPassword
    };
  }
}

// Initialize global auth manager
window.authManager = new AuthManager();

// Utility functions for UI
function showAuthMessage(message, type = 'info') {
  // Remove existing messages
  const existingMessage = document.querySelector('.auth-message');
  if (existingMessage) {
    existingMessage.remove();
  }

  const messageDiv = document.createElement('div');
  messageDiv.className = `auth-message auth-message-${type}`;
  messageDiv.innerHTML = `
    <div class="auth-message-content">
      <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
      <span>${message}</span>
    </div>
  `;

  // Add styles
  messageDiv.style.cssText = `
    position: fixed;
    top: 20px;
    right: 20px;
    z-index: 10000;
    padding: 15px 20px;
    border-radius: 8px;
    color: white;
    font-weight: 500;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    animation: slideInRight 0.3s ease-out;
    max-width: 400px;
  `;

  if (type === 'success') {
    messageDiv.style.background = 'linear-gradient(135deg, #4caf50, #45a049)';
  } else if (type === 'error') {
    messageDiv.style.background = 'linear-gradient(135deg, #f44336, #e53935)';
  } else {
    messageDiv.style.background = 'linear-gradient(135deg, #2196f3, #1976d2)';
  }

  document.body.appendChild(messageDiv);

  // Auto remove after 5 seconds
  setTimeout(() => {
    if (messageDiv.parentNode) {
      messageDiv.style.animation = 'slideOutRight 0.3s ease-out';
      setTimeout(() => {
        if (messageDiv.parentNode) {
          messageDiv.remove();
        }
      }, 300);
    }
  }, 5000);
}

// Add CSS animations
const authStyles = document.createElement('style');
authStyles.textContent = `
  @keyframes slideInRight {
    from {
      opacity: 0;
      transform: translateX(100%);
    }
    to {
      opacity: 1;
      transform: translateX(0);
    }
  }

  @keyframes slideOutRight {
    from {
      opacity: 1;
      transform: translateX(0);
    }
    to {
      opacity: 0;
      transform: translateX(100%);
    }
  }

  .auth-message-content {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .auth-message-content i {
    font-size: 1.2rem;
  }
`;
document.head.appendChild(authStyles);

// Check authentication on protected pages
async function requireAuth(options = {}) {
  // Authentication not required — allow access to all users.
  return true;
}

// Redirect if already logged in
function redirectIfLoggedIn() {
  if (window.authManager.isLoggedIn()) {
    window.location.href = '/main.html';
  }
}