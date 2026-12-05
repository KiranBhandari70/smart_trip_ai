// Express route definitions for generating, saving, listing, updating, and deleting trips under /api/trips.
// All trip routes require JWT authentication so users can only access and modify their own travel itineraries.

import express from 'express';
import {
    saveTrip,
    getUserTrips,
    updateTrip,
    deleteTrip,
    generateTrip,
} from '../controllers/tripController.js';
import { protect } from '../middlewares/authMiddleware.js';

// Create an Express router and require a valid logged-in user for every /api/trips endpoint.
const router = express.Router();

router.use(protect);

// GET /api/trips lists all saved trips for the user, and POST /api/trips creates or updates a saved trip.
router.route('/')
  .get(getUserTrips)
  .post(saveTrip);

// POST /api/trips/generate directly invokes the AI trip planner from form preferences and saves the resulting itinerary.
router.post('/generate', generateTrip);

// PUT /api/trips/:id edits an existing trip by ID, and DELETE /api/trips/:id removes it from MongoDB.
router.route('/:id')
  .put(updateTrip)
  .delete(deleteTrip);

export default router;
