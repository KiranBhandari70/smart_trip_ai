import * as attractionService from "../../services/DataSetServices/touristAttractionService.js";

export const searchAttractions = async (req, res) => {
  try {
    const { q } = req.query;

    const attractions = await attractionService.searchAttractions(q);

    res.status(200).json({
      success: true,
      count: attractions.length,
      data: attractions,
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      message: error.message,
    });
  }
};

export const getAllAttractions = async (req, res) => {
  try {
    const attractions = await attractionService.getAllAttractions();

    res.status(200).json({
      success: true,
      count: attractions.length,
      data: attractions,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};

export const getAttractionById = async (req, res) => {
  try {
    const attraction = await attractionService.getAttractionById(req.params.id);

    if (!attraction) {
      return res.status(404).json({
        success: false,
        message: "Attraction not found",
      });
    }

    res.status(200).json({
      success: true,
      data: attraction,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};

export const getAttractionsByCountry = async (req, res) => {
  try {
    const attractions = await attractionService.getAttractionsByCountry(
      req.params.country
    );

    res.status(200).json({
      success: true,
      count: attractions.length,
      data: attractions,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};

export const getAttractionsByType = async (req, res) => {
  try {
    const attractions = await attractionService.getAttractionsByType(
      req.params.type
    );

    res.status(200).json({
      success: true,
      count: attractions.length,
      data: attractions,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: error.message,
    });
  }
};