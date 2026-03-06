const mongoose = require("mongoose");

const FeedbackSchema = new mongoose.Schema(
  {
    userId: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: false },
    name: { type: String, required: true, trim: true },
    email: { type: String, required: false, trim: true, lowercase: true },
    feedback: { type: String, required: true, trim: true, maxlength: 5000 },
    meta: { type: Object, required: false },
  },
  { timestamps: true }
);

module.exports = mongoose.model("Feedback", FeedbackSchema);
