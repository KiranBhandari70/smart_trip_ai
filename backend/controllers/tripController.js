import mongoose from "mongoose";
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

const sanitizeTripPayload = (body = {}) => {
  const {
    _id: _ignoredId,
    userId: _ignoredUserId,
    createdAt: _ignoredCreatedAt,
    updatedAt: _ignoredUpdatedAt,
    __v: _ignoredV,
    ...cleanFields
  } = body || {};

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

const syncConversationItinerary = async (userId, trip) => {
  try {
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
    // Non-fatal if conversation sync fails
  }
};

/**
 * Save a newly generated or existing trip
 */
export const saveTrip = async (req, res, next) => {
  try {
    const rawId = req.body?._id;
    const hasValidId =
      rawId !== undefined &&
      rawId !== null &&
      String(rawId).trim() !== "" &&
      String(rawId).trim() !== "null" &&
      mongoose.Types.ObjectId.isValid(String(rawId));

    const cleanFields = sanitizeTripPayload(req.body);
    if (
      !hasValidId &&
      (!cleanFields.title ||
        /^Trip to /i.test(String(cleanFields.title).trim()) ||
        /^Your Trip Itinerary$/i.test(String(cleanFields.title).trim()))
    ) {
      const existingCount = await Trip.countDocuments({ userId: req.user.id });
      const nextIndex = existingCount + 1;
      cleanFields.title = cleanFields.destination
        ? `Trip_Itinerary_${nextIndex} (${cleanFields.destination})`
        : `Trip_Itinerary_${nextIndex}`;
    }
    const tripData = {
      ...cleanFields,
      userId: req.user.id,
      status: "saved",
    };

    const trip = hasValidId
      ? await Trip.findOneAndUpdate(
          { _id: String(rawId), userId: req.user.id },
          { $set: tripData },
          { new: true, upsert: true, runValidators: true },
        )
      : await Trip.create(tripData);

    await syncConversationItinerary(req.user.id, trip);

    res.status(201).json({
      success: true,
      data: trip,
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
    const trips = await Trip.find({ userId: req.user.id }).sort("-createdAt");
    res.status(200).json({
      success: true,
      data: trips,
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
    const tripId = String(req.params.id || "").trim();
    const updateFields = sanitizeTripPayload(req.body);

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

    const trip = await Trip.findOneAndUpdate(
      { _id: tripId, userId: req.user.id },
      { $set: updateFields },
      { new: true, runValidators: true },
    );

    if (!trip) {
      return res.status(404).json({
        success: false,
        message: "Trip not found",
      });
    }

    await syncConversationItinerary(req.user.id, trip);

    res.status(200).json({
      success: true,
      data: trip,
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
