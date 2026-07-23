import * as tripService from "../services/tripservice.js";

export const generateTrip = async (req, res) => {
  try {
    const trip = await tripService.generateTrip(req.body);

    res.status(200).json({
      success: true,
      data: trip,
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      message: error.message,
    });
  }
};