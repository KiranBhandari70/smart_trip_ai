import Trip from "../models/tripModel.js";
import { generateTrip } from "../services/tripService.js";

// Generate AI trip and save it
export const generateAndSaveTrip = async (req, res) => {
  try {
    const {
      destination,
      budget,
      days,
      travelType,
      interests,
    } = req.body;

    // Generate itinerary
    const itinerary = await generateTrip(req.body);

    // Save trip
    const savedTrip = await Trip.create({
      user: req.user.id,
      destination,
      budget,
      duration: days,
      travelType,
      interests,
      itinerary,
      isSaved: true,
    });

    res.status(201).json({
      success: true,
      message: "Trip generated successfully",
      data: savedTrip,
    });

  } catch (error) {
    console.error(error);

    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};

// Get profile statistics
export const getTripStatistics = async (req, res) => {
  try {
    const tripsPlanned = await Trip.countDocuments({
      user: req.user.id,
    });

    const savedTrips = await Trip.countDocuments({
      user: req.user.id,
      isSaved: true,
    });

    res.json({
      success: true,
      data: {
        tripsPlanned,
        savedTrips,
      },
    });

  } catch (error) {
    console.error(error);

    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};