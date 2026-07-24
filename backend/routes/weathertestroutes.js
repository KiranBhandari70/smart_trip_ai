import express from "express";
import { getWeather } from "../services/weatherservice.js";

const router = express.Router();

router.get("/", async (req, res) => {
  const weather = await getWeather(28.2096, 83.9856);

  res.json(weather);
});

export default router;