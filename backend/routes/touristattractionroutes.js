import express from "express";
import {
  searchAttractions,
  getAllAttractions,
  getAttractionById,
  getAttractionsByCountry,
  getAttractionsByType,
} from "../controllers/touristattractioncontroller.js";

const router = express.Router();

router.get("/", getAllAttractions);

router.get("/search", searchAttractions);

router.get("/country/:country", getAttractionsByCountry);

router.get("/type/:type", getAttractionsByType);

router.get("/:id", getAttractionById);

export default router;