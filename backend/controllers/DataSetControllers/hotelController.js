import * as hotelService from "../../services/DataSetServices/hotelService.js";

export const getAllHotels = async (req, res) => {
  try {
    const hotels = await hotelService.getAllHotels();

    res.status(200).json({
      success: true,
      count: hotels.length,
      data: hotels,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};

export const searchHotels = async (req, res) => {
  try {
    const { city } = req.query;

    const hotels = await hotelService.searchHotels(city);

    res.status(200).json({
      success: true,
      count: hotels.length,
      data: hotels,
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      message: error.message,
    });
  }
};

export const getHotelById = async (req, res) => {
  try {
    const hotel = await hotelService.getHotelById(req.params.id);

    if (!hotel) {
      return res.status(404).json({
        success: false,
        message: "Hotel not found",
      });
    }

    res.status(200).json({
      success: true,
      data: hotel,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};

export const filterHotels = async (req, res) => {
  try {
    const hotels = await hotelService.filterHotels(req.query);

    res.status(200).json({
      success: true,
      count: hotels.length,
      data: hotels,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};