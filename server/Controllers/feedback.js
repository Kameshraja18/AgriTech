const Feedback = require("../models/feedback");
const jwt = require("jsonwebtoken");

// Helper to optionally get userId from Authorization header
function getUserIdFromAuthHeader(req) {
  try {
    const authHeader = req.headers["authorization"] || "";
    const token = authHeader.startsWith("Bearer ") ? authHeader.slice(7) : null;
    if (!token) return null;
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    return decoded.userId || null;
  } catch (_) {
    return null;
  }
}

exports.create = async (req, res) => {
  try {
    const { name, email, feedback } = req.body || {};
    if (!name || !feedback)
      return res.status(400).json({ message: "Missing required fields" });

    const userId = getUserIdFromAuthHeader(req);
    const doc = await Feedback.create({ userId, name, email, feedback });
    return res.status(201).json({ id: doc._id, createdAt: doc.createdAt });
  } catch (err) {
    return res.status(500).json({ message: err.message });
  }
};

exports.list = async (req, res) => {
  try {
    // Public listing of recent feedbacks (no PII beyond provided)
    const items = await Feedback.find({}, { __v: 0 })
      .sort({ createdAt: -1 })
      .limit(100);
    return res.json(items);
  } catch (err) {
    return res.status(500).json({ message: err.message });
  }
};
