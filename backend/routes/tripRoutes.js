import express from "express";
import {
  saveTrip,
} from "../controllers/tripController.js";
import { protect } from "../middlewares/authMiddleware.js";

const router = express.Router();

router.post("/generate", protect, saveTrip);

export default router;