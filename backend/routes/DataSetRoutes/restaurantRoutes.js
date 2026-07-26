import express from "express";
import {
  getAllRestaurants,
  searchRestaurants,
  getRestaurantById,
  filterRestaurants,
} from "../../controllers/DataSetControllers/restaurantController.js";

const router = express.Router();

router.get("/", getAllRestaurants);

router.get("/search", searchRestaurants);

router.get("/filter", filterRestaurants);

router.get("/:id", getRestaurantById);

export default router;