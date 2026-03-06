async function handleRegister(event) {
	event.preventDefault();
	const email = document.getElementById('email')?.value;
	const password = document.getElementById('password')?.value;
	const btn = document.getElementById('loginBtn');
	const originalText = btn ? btn.textContent : '';
	if (btn) {
		btn.classList.add('loading');
		btn.disabled = true;
		btn.textContent = 'Signing in...';
	}
	const fullname = document.getElementById('fullname')?.value || email;
	const role = document.getElementById('role')?.value || 'farmer';
	try {
		const res = await fetch('/api/auth/register', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ username: fullname, email, password, role })
		});
		const data = await res.json();
		if (!res.ok) throw new Error(data.message || 'Failed to register');
		alert('Registration successful. Please login.');
	// Auth disabled: no forced redirects
	} catch (err) {
		alert(err.message);
	}
}
		if (btn) {
			btn.classList.remove('loading');
			btn.disabled = false;
			btn.textContent = originalText || 'Login';
		}

async function handleLogin(event) {
	event.preventDefault();
	const email = document.getElementById('email').value;
	const password = document.getElementById('password').value;
	try {
		const res = await fetch('/api/auth/login', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			credentials: 'include', // carry refresh cookie
			body: JSON.stringify({ email, password })
		});
		let data = {};
		try { data = await res.json(); } catch (_) {}
		if (!res.ok) {
			// Fallback to client-side auth manager
			if (window.authManager) {
				const out = window.authManager.login(email, password);
				if (!out.success) throw new Error(out.message || 'Login failed');
				alert('Login successful!');
				window.location.href = 'main.html';
				return;
			}
			throw new Error(data.message || 'Login failed');
		}
		// Store access token in memory/localStorage for demo; prefer memory + refresh flow
		localStorage.setItem('fa_access_token', data.accessToken);
		alert('Login successful!');
		window.location.href = 'main.html';
	} catch (err) {
		alert(err.message);
	}
}

function togglePassword() {
	const passwordInput = document.getElementById("password");
	const eyeIcon = document.getElementById("password-eye");

	if (passwordInput.type === "password") {
		passwordInput.type = "text";
		eyeIcon.className = "fas fa-eye-slash";
	} else {
		passwordInput.type = "password";
		eyeIcon.className = "fas fa-eye";
	}
}
