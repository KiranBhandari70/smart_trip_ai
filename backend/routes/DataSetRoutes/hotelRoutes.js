import express from "express";
import {
  getAllHotels,
  searchHotels,
  getHotelById,
  filterHotels,
} from "../../controllers/DataSetControllers/hotelController.js";

const router = express.Router();

router.get("/", getAllHotels);

router.get("/search", searchHotels);

router.get("/filter", filterHotels);

router.get("/:id", getHotelById);

export default router;