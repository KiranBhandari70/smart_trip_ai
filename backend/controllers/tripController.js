import Trip from "../models/tripModel.js";
import Conversation from "../models/conversationModel.js";
import { generateAndSaveTrip } from "../services/tripGenerationService.js";

export const createGenerateTripController = (generate = generateAndSaveTrip) =>
  async (req, res, next) => {
    try {
      const trip = await generate(req.user.id, req.body);
      res.status(201).json({ success: true, data: trip });
    } catch (error) {
      next(error);
    }
  };

export const generateTrip = createGenerateTripController();

/**
 * Save a newly generated or existing trip
 */
export const saveTrip = async (req, res, next) => {
  try {
    const { _id, userId: _ignoredUserId, ...safeBody } = req.body || {};
    const tripData = {
      ...safeBody,
      userId: req.user.id,
      status: 'saved',
    };
    const trip = _id
      ? await Trip.findOneAndUpdate(
          { _id, userId: req.user.id },
          tripData,
          { new: true, upsert: true, runValidators: true }
        )
      : await Trip.create(tripData);
    res.status(201).json({
      success: true,
      data: trip
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Get all trips for the authenticated user
 */
export const getUserTrips = async (req, res, next) => {
  try {
    const trips = await Trip.find({ userId: req.user.id }).sort('-createdAt');
    res.status(200).json({
      success: true,
      data: trips
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Update an existing trip (Editing)
 */
export const updateTrip = async (req, res, next) => {
  try {
    const { _id: _ignoredId, userId: _ignoredUserId, ...updateFields } = req.body || {};
    const trip = await Trip.findOneAndUpdate(
      { _id: req.params.id, userId: req.user.id },
      updateFields,
      { new: true, runValidators: true }
    );

    if (!trip) {
      return res.status(404).json({
        success: false,
        message: 'Trip not found'
      });
    }

    // Keep any chat conversation referencing this itinerary in sync
    try {
      const tripObj = typeof trip.toObject === 'function' ? trip.toObject() : trip;
      await Conversation.updateMany(
        { userId: req.user.id, 'lastItinerary._id': trip._id },
        { $set: { lastItinerary: tripObj } }
      );
    } catch {
      // Non-fatal if conversation sync fails
    }

    res.status(200).json({
      success: true,
      data: trip
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Delete a trip
 */
export const deleteTrip = async (req, res, next) => {
  try {
    const trip = await Trip.findOneAndDelete({
      _id: req.params.id,
      userId: req.user.id
    });

    if (!trip) {
      return res.status(404).json({
        success: false,
        message: 'Trip not found'
      });
    }

    res.status(200).json({
      success: true,
      message: 'Trip deleted successfully'
    });
  } catch (error) {
    next(error);
  }
};
