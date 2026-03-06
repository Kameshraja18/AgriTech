const jwt = require("jsonwebtoken");

exports.verifyToken = (req, res, next) => {
  try {
    const authHeader = req.headers["authorization"];
    // Prefer Authorization header, fallback to accessToken cookie
    let token = null;
    if (authHeader) {
      token = authHeader.split(" ")[1];
    }
    if (!token && req.cookies && req.cookies.accessToken) {
      token = req.cookies.accessToken;
    }
    if (!token) {
      return res.status(401).json({ message: "Token missing" });
    }

    jwt.verify(token, process.env.JWT_SECRET, (err, decoded) => {
      if (err)
        return res.status(403).json({ message: "Invalid or expired token" });
      req.userId = decoded.userId;
      next();
    });
  } catch (error) {
    res.status(500).json({ message: error.message });
  }
};
