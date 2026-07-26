import * as cityService from "../../services/DataSetServices/cityService.js";

/**
 * GET /api/cities/search?q=Pok
 */
export const searchCities = async (req, res) => {
  try {
    const { q } = req.query;

    const cities = await cityService.searchCities(q);

    res.status(200).json({
      success: true,
      count: cities.length,
      data: cities,
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      message: error.message,
    });
  }
};

/**
 * GET /api/cities/:id
 */
export const getCityById = async (req, res) => {
  try {
    const city = await cityService.getCityById(req.params.id);

    if (!city) {
      return res.status(404).json({
        success: false,
        message: "City not found",
      });
    }

    res.status(200).json({
      success: true,
      data: city,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};

/**
 * GET /api/cities
 */
export const getAllCities = async (req, res) => {
  try {
    const cities = await cityService.getAllCities();

    res.status(200).json({
      success: true,
      count: cities.length,
      data: cities,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};