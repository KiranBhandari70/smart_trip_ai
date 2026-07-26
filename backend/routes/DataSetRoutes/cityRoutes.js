import express from "express";
import {
  searchCities,
  getCityById,
  getAllCities,
} from "../../controllers/DataSetControllers/cityController.js";

const router = express.Router();

router.get("/", getAllCities);

router.get("/search", searchCities);

router.get("/:id", getCityById);

export default router;