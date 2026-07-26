import axios from "axios";

export const getNearbyAttractions = async (
    latitude,
    longitude,
    radius = 5000
) => {
    // Increased internal timeout to 30s
    const overpassQuery = `[out:json][timeout:30];(node["tourism"](around:${radius},${latitude},${longitude});way["tourism"](around:${radius},${latitude},${longitude});relation["tourism"](around:${radius},${latitude},${longitude}););out center;`;

    // List of reliable Overpass mirrors to handle 504/429 errors
    const endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
        "https://z.overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter"
    ];

    for (const endpoint of endpoints) {
        try {
            const response = await axios.get(endpoint, {
                params: {
                    data: overpassQuery
                },
                headers: {
                    "User-Agent": "SmartTripAI/1.0 (https://github.com/KiranBhandari70/smart_trip_ai)"
                },
                timeout: 45000 // 45 seconds max per attempt
            });

            if (response.data && response.data.elements) {
                console.log(`✅ Success from OSM mirror: ${endpoint}`);
                return response.data.elements;
            }
        } catch (error) {
            const status = error.response ? error.response.status : "TIMEOUT";
            console.warn(`⚠️ OSM mirror ${endpoint} failed (${status}). Trying next...`);
        }
    }

    console.error("❌ All OSM mirrors failed or timed out.");
    return [];
};