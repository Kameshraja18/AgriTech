const express = require("express");
const router = express.Router();
const ctrl = require("../Controllers/feedback");

// Public endpoints (optionally use Bearer token to associate user)
router.post("/", ctrl.create);
router.get("/", ctrl.list);

module.exports = router;
