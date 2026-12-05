// Express controller functions for generating, saving, listing, editing, and deleting travel itineraries.
// Sanitizes incoming client payloads, keeps linked chat conversations in sync, and stores trips in MongoDB.

import mongoose from "mongoose";
import Trip from "../models/tripModel.js";
import Conversation from "../models/conversationModel.js";
import { generateAndSaveTrip } from "../services/tripGenerationService.js";

// Factory that builds the POST /api/trips/generate controller (accepts an injectable generator for easy testing).
export const createGenerateTripController = (generate = generateAndSaveTrip) =>
  async (req, res, next) => {
    try {
      // Generate a complete Nepal trip itinerary for the authenticated user and return HTTP 201 Created.
      const trip = await generate(req.user.id, req.body);
      res.status(201).json({ success: true, data: trip });
    } catch (error) {
      next(error);
    }
  };

// Default Express handler for POST /api/trips/generate using the production tripGenerationService.
export const generateTrip = createGenerateTripController();

// Helper function that strips protected Mongoose metadata fields and normalizes nested day, activity, and schedule arrays.
const sanitizeTripPayload = (body = {}) => {
  // Remove immutable top-level database fields so clients cannot overwrite userId, _id, or timestamps.
  const {
    _id: _ignoredId,
    userId: _ignoredUserId,
    createdAt: _ignoredCreatedAt,
    updatedAt: _ignoredUpdatedAt,
    __v: _ignoredV,
    ...cleanFields
  } = body || {};

  // Clean temporary client IDs inside each day's activities and schedule items and recalculate totalDays.
  if (Array.isArray(cleanFields.days)) {
    cleanFields.days = cleanFields.days.map((day, idx) => {
      const { _id: _dayId, ...dayRest } = day || {};
      const activities = Array.isArray(dayRest.activities)
        ? dayRest.activities.map((act) => {
            const { _id: _actId, _localId: _local, ...actRest } = act || {};
            return actRest;
          })
        : [];
      const schedule = Array.isArray(dayRest.schedule)
        ? dayRest.schedule.map((item) => {
            const { _id: _schedId, ...itemRest } = item || {};
            return itemRest;
          })
        : [];
      return {
        ...dayRest,
        day: Number(dayRest.day) || idx + 1,
        activities,
        schedule,
      };
    });
    cleanFields.totalDays = cleanFields.days.length;
  }

  return cleanFields;
};

// Helper function that updates `lastItinerary` inside any matching Conversation document when a saved trip is edited.
const syncConversationItinerary = async (userId, trip) => {
  try {
    // Match both string and ObjectId forms of the trip ID so chat history reflects user edits immediately.
    const tripObj = typeof trip.toObject === "function" ? trip.toObject() : trip;
    const idCandidates = [trip._id, String(trip._id)];
    if (mongoose.Types.ObjectId.isValid(String(trip._id))) {
      idCandidates.push(new mongoose.Types.ObjectId(String(trip._id)));
    }
    await Conversation.updateMany(
      { userId, "lastItinerary._id": { $in: idCandidates } },
      { $set: { lastItinerary: tripObj } },
    );
  } catch {
  }
};

// Handles POST /api/trips: saves a new trip or updates an existing trip when a valid MongoDB ObjectId is provided.
export const saveTrip = async (req, res, next) => {
  try {
    // Check whether the request body already carries a valid MongoDB ObjectId for upserting.
    const rawId = req.body?._id;
    const hasValidId =
      rawId !== undefined &&
      rawId !== null &&
      String(rawId).trim() !== "" &&
      String(rawId).trim() !== "null" &&
      mongoose.Types.ObjectId.isValid(String(rawId));

    // Sanitize the trip payload and replace missing or legacy auto-generated titles with a clean "Trip to <Destination>" title.
    const cleanFields = sanitizeTripPayload(req.body);
    const legacyMatch = String(cleanFields.title || "")
      .trim()
      .match(/^Trip_Itinerary_\d+(?:\s*\(([^)]+)\))?$/i);
    if (!cleanFields.title || legacyMatch) {
      const dest = (legacyMatch?.[1] || cleanFields.destination || "").toString().trim();
      cleanFields.title = dest ? `Trip to ${dest}` : "Your Trip Itinerary";
    }
    const tripData = {
      ...cleanFields,
      userId: req.user.id,
      status: "saved",
    };

    // Update the existing Trip document if `hasValidId` is true, or insert a brand-new Trip document otherwise.
    const trip = hasValidId
      ? await Trip.findOneAndUpdate(
          { _id: String(rawId), userId: req.user.id },
          { $set: tripData },
          { new: true, upsert: true, runValidators: true },
        )
      : await Trip.create(tripData);

    // Keep any linked chat conversation snapshot synchronized with the saved trip.
    await syncConversationItinerary(req.user.id, trip);

    res.status(201).json({
      success: true,
      data: trip,
    });
  } catch (error) {
    next(error);
  }
};

// Handles GET /api/trips: fetches all saved trips belonging to the logged-in user, sorted newest-first.
export const getUserTrips = async (req, res, next) => {
  try {
    const trips = await Trip.find({ userId: req.user.id }).sort("-createdAt");
    res.status(200).json({
      success: true,
      data: trips,
    });
  } catch (error) {
    next(error);
  }
};

// Handles PUT /api/trips/:id: updates an existing trip (or creates one if the client passed a temporary/null ID).
export const updateTrip = async (req, res, next) => {
  try {
    const tripId = String(req.params.id || "").trim();
    const updateFields = sanitizeTripPayload(req.body);

    // If the URL parameter is empty or not a valid MongoDB ObjectId, save the payload as a newly created trip.
    if (!tripId || tripId === "null" || !mongoose.Types.ObjectId.isValid(tripId)) {
      const created = await Trip.create({
        ...updateFields,
        userId: req.user.id,
        status: "saved",
      });
      return res.status(200).json({
        success: true,
        data: created,
      });
    }

    // Find the trip owned by this user, apply the sanitized changes, and run schema validators.
    const trip = await Trip.findOneAndUpdate(
      { _id: tripId, userId: req.user.id },
      { $set: updateFields },
      { new: true, runValidators: true },
    );

    // Return 404 if no matching trip exists for this user.
    if (!trip) {
      return res.status(404).json({
        success: false,
        message: "Trip not found",
      });
    }

    // Sync the updated itinerary back into any chat session that originally generated it.
    await syncConversationItinerary(req.user.id, trip);

    res.status(200).json({
      success: true,
      data: trip,
    });
  } catch (error) {
    next(error);
  }
};

// Handles DELETE /api/trips/:id: permanently removes a user's trip from MongoDB after verifying ownership.
export const deleteTrip = async (req, res, next) => {
  try {
    // Delete only when both `_id` and `userId` match so users cannot delete someone else's trip.
    const trip = await Trip.findOneAndDelete({
      _id: req.params.id,
      userId: req.user.id,
    });

    if (!trip) {
      return res.status(404).json({
        success: false,
        message: "Trip not found",
      });
    }

    res.status(200).json({
      success: true,
      message: "Trip deleted successfully",
    });
  } catch (error) {
    next(error);
  }
};
