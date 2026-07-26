import express from "express";
import { getNearbyAttractions } from "../../services/APIServices/osmService.js";

const router = express.Router();

router.get("/", async (req, res) => {

    const attractions = await getNearbyAttractions(
        28.2096,
        83.9856
    );

    res.json(attractions);

});

export default router;