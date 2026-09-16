import express from 'express';
import {
    saveTrip,
    getUserTrips,
    updateTrip,
    deleteTrip
} from '../controllers/tripController.js';
import { protect } from '../middlewares/authMiddleware.js';

const router = express.Router();

router.use(protect); // Ensure all trip routes are protected

router.route('/')
  .get(getUserTrips)
  .post(saveTrip);

router.route('/:id')
  .put(updateTrip)
  .delete(deleteTrip);

export default router;
