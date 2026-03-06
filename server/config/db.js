const mongoose = require("mongoose");

const connectDB = async () => {
  try {
    const uri = (process.env.MONGO_URI || "mongodb://localhost:27017/farm_sage_db").trim();

    // Mongoose v8+ no longer supports useNewUrlParser/useUnifiedTopology.
    // Keep options object for TLS and future tweaks.
    const options = {};

    // Only force TLS for Atlas/SRV connections or when explicitly requested.
    if (uri.startsWith("mongodb+srv://") || process.env.MONGO_TLS === "true") {
      options.tls = true;
    }

    await mongoose.connect(uri, options);
    console.log("MongoDB Connected");
  } catch (error) {
    console.error("MongoDB connection failed:", error.message);
    // Don't crash the server; routes can return 503 if DB is required.
  }
};

module.exports = connectDB;
