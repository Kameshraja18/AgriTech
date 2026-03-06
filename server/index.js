require("dotenv").config();
const express = require("express");
const mongoose = require("mongoose");
const cookieParser = require("cookie-parser");
const cors = require("cors");
const helmet = require("helmet");
const authRoutes = require("./Routes/user.js");
const feedbackRoutes = require("./Routes/feedback.js");
const connectDB = require("./config/db");

const app = express();

// Dev-friendly defaults (avoid runtime failures when .env is missing)
if (!process.env.JWT_SECRET) process.env.JWT_SECRET = "dev_jwt_secret_change_me";
if (!process.env.JWT_REFRESH_SECRET) process.env.JWT_REFRESH_SECRET = "dev_jwt_refresh_secret_change_me";

// Security HTTP headers
app.use(helmet());

// Enable CORS for all origins in development
//just for development purpose
// In production, configure it to allow only your frontend domains
app.use(
  cors({
    origin: "*",
    credentials: true,
  })
);

app.use(express.json());
app.use(cookieParser());

// Connect to MongoDB
connectDB();

// Mount routes
app.use("/api/auth", authRoutes);
app.use("/api/feedback", feedbackRoutes);

// Basic error handler middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ message: "Server Error" });
});

const PORT = process.env.PORT || 5050;
app.listen(PORT, () => console.log(`Server running on port ${PORT}`));
