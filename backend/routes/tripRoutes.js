import express from 'express';
import {
    saveTrip,
    getUserTrips,
    updateTrip,
    deleteTrip,
    generateTrip,
} from '../controllers/tripController.js';
import { protect } from '../middlewares/authMiddleware.js';

const router = express.Router();

router.use(protect); // Ensure all trip routes are protected

router.route('/')
  .get(getUserTrips)
  .post(saveTrip);

router.post('/generate', generateTrip);

router.route('/:id')
  .put(updateTrip)
  .delete(deleteTrip);

export default router;
