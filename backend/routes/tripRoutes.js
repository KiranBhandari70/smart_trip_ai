import express from "express";
import {
  generateAndSaveTrip,
  getTripStatistics,
} from "../controllers/tripController.js";
import { protect } from "../middlewares/authMiddleware.js";

const router = express.Router();

router.post("/generate", protect, generateAndSaveTrip);
router.get("/statistics", protect, getTripStatistics);

export default router;