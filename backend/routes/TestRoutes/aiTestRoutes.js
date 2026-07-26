import express from "express";
import { generateItinerary } from "../../services/APIServices/aiService.js";

const router = express.Router();

router.get("/", async (req, res) => {
  try {
    const result = await generateItinerary(
      "Generate a simple 2-day itinerary for Pokhara, Nepal."
    );

    res.json({
      success: true,
      itinerary: result,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
});

export default router;