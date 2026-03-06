const User = require("../models/user");
const jwt = require("jsonwebtoken");
const { OAuth2Client } = require("google-auth-library");

// Role validation removed: all users will be created with the 'general' role by default.

// Google OAuth client (use GOOGLE_CLIENT_ID in env)
let googleClient = null;
try {
  if (process.env.GOOGLE_CLIENT_ID) {
    googleClient = new OAuth2Client(process.env.GOOGLE_CLIENT_ID);
  }
} catch (_) { /* ignore */ }

// User Registration
exports.register = async (req, res) => {
  const { username, email, password } = req.body;
  try {
    const normalizedRole = "general";

    // Check if user exists
    const existingUser = await User.findOne({ email });
    if (existingUser)
      return res
        .status(400)
        .json({ message: "User with this email already exists" });

    // Create new user (role field removed from schema)
    const user = new User({ username, email, password });
    await user.save();

    res.status(201).json({ message: "User registered successfully" });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

// User Login
exports.login = async (req, res) => {
  const { email, password } = req.body;
  try {
    const user = await User.findOne({ email });
    if (!user)
      return res.status(400).json({ message: "Invalid email or password" });

    // Compare password
    const isMatch = await user.comparePassword(password);
    if (!isMatch)
      return res.status(400).json({ message: "Invalid email or password" });

    // Generate tokens
    const tokens = user.generateTokens();

    // Set access token as HTTP-only cookie (helps Flask enforce role-based access)
    res.cookie("accessToken", tokens.accessToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "Strict",
      path: "/",
      maxAge: 15 * 60 * 1000, // 15 minutes
    });

    // Set refresh token as HTTP-only cookie
    res.cookie("refreshToken", tokens.refreshToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "Strict",
      path: "/",
      maxAge: 7 * 24 * 60 * 60 * 1000, // 7 days
    });

    res.json({
      accessToken: tokens.accessToken,
      user: {
        id: user._id,
        username: user.username,
        email: user.email,
      },
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

// Logout - clear refresh token cookie
exports.logout = (req, res) => {
  res.clearCookie("accessToken", {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "Strict",
    path: "/",
  });
  res.clearCookie("refreshToken", {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "Strict",
    path: "/",
  });

  // Back-compat: clear cookies that may have been created before we set `path: '/'`
  // (default cookie path becomes '/api/auth' for auth endpoints).
  res.clearCookie("accessToken", {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "Strict",
    path: "/api/auth",
  });
  res.clearCookie("refreshToken", {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "Strict",
    path: "/api/auth",
  });

  res.json({ message: "Logged out successfully" });
};

// Protected Profile - requires auth middleware
exports.profile = async (req, res) => {
  try {
    const user = await User.findById(req.userId).select("-password");
    if (!user) return res.status(404).json({ message: "User not found" });
    console.log(user);
    res.json(user);
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

// Refresh access token using refresh token cookie
exports.refreshToken = (req, res) => {
  const refreshToken = req.cookies.refreshToken;
  if (!refreshToken)
    return res.status(401).json({ message: "No refresh token, login again" });

  try {
    const payload = jwt.verify(refreshToken, process.env.JWT_REFRESH_SECRET);
    const tokens = jwt.sign(
      { userId: payload.userId },
      process.env.JWT_SECRET,
      { expiresIn: "15m" }
    );
    // Optionally regenerate refresh token here as well

    res.json({ accessToken: tokens });
  } catch (err) {
    res.status(403).json({ message: "Invalid refresh token, login again" });
  }
};

// Google Sign-In with ID Token (Firebase or Google client)
exports.googleLogin = async (req, res) => {
  try {
    const { idToken, email: rawEmail, name } = req.body || {};
    if (!idToken && !rawEmail) {
      return res.status(400).json({ message: "Missing idToken or email" });
    }

    let email = rawEmail;
    // Verify ID token when client id is configured
    if (idToken && googleClient) {
      const ticket = await googleClient.verifyIdToken({ idToken, audience: process.env.GOOGLE_CLIENT_ID });
      const payload = ticket.getPayload();
      email = payload?.email || email;
    }
    if (!email) return res.status(400).json({ message: "Unable to resolve email from token" });

    // Upsert user
    let user = await User.findOne({ email });
    if (!user) {
      // Create a strong random placeholder password (won't be used for Google auth)
      const randomPass = require("crypto").randomBytes(16).toString("hex") + "#Aa1";
      user = new User({
        username: name || email.split("@")[0],
        email,
        password: randomPass,
      });
      await user.save();
    }

    const tokens = user.generateTokens();

    res.cookie("accessToken", tokens.accessToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "Strict",
      path: "/",
      maxAge: 15 * 60 * 1000,
    });
    res.cookie("refreshToken", tokens.refreshToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "Strict",
      path: "/",
      maxAge: 7 * 24 * 60 * 60 * 1000,
    });

    res.json({
      accessToken: tokens.accessToken,
      message: "Google login successful",
      user: {
        id: user._id,
        username: user.username,
        email: user.email,
      },
    });
  } catch (err) {
    console.error("Google login error:", err);
    res.status(500).json({ message: "Google login failed" });
  }
};
