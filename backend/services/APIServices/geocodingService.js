import axios from "axios";

/**
 * Find coordinates for a city name using OSM Photon (Free Geocoding API)
 */
export const getCoordinates = async (query) => {
    try {
        const response = await axios.get("https://photon.komoot.io/api/", {
            params: {
                q: query,
                limit: 1
            },
            timeout: 5000
        });

        if (response.data && response.data.features && response.data.features.length > 0) {
            const feature = response.data.features[0];
            const [longitude, latitude] = feature.geometry.coordinates;
            return {
                latitude,
                longitude,
                name: feature.properties.name,
                country: feature.properties.country
            };
        }
        return null;
    } catch (error) {
        console.error("Geocoding Error:", error.message);
        return null;
    }
};
