// This service answers general travel questions directly from Smart Trip AI's trained Nepal travel dataset.
// Instead of guessing or hallucinating places, it searches verified districts, destinations, attractions,
// and local dishes to return grounded factual replies in chat.

// Lowercases text and strips punctuation so place names and search terms can be compared reliably.
const normalize = (value = "") => String(value).toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

// Common filler words ignored when breaking a user's question into meaningful search keywords.
const STOP_WORDS = new Set([
  "what", "which", "where", "when", "would", "could", "should", "tell", "show",
  "give", "find", "list", "about", "there", "their", "from", "with", "that",
  "this", "have", "does", "best", "good", "please", "near", "visit", "travel",
  "attraction", "attractions", "destination", "destinations", "district", "districts",
  "place", "places", "things", "thing", "explore", "recommend", "suggest",
]);

// Splits a user question into clean search keywords longer than two characters, excluding stop words.
const tokenize = (value) => normalize(value)
  .split(/\s+/)
  .filter((word) => word.length > 2 && !STOP_WORDS.has(word));

// Checks whether a full place, food, or attraction name appears as whole words inside the normalized query.
const nameIsInQuery = (query, name) => {
  const normalizedName = normalize(name);
  return normalizedName.length >= 3 && ` ${query} `.includes(` ${normalizedName} `);
};

// Combines all searchable text fields of an attraction record into one string for keyword scoring.
const attractionText = (attraction) => [
  attraction.attraction_name,
  attraction.category,
  attraction.description,
  attraction.best_season,
  attraction.destination_name,
  attraction.district_name,
].join(" ");

// Calculates a relevance score for a dataset record based on how many query keywords it contains, giving extra weight to longer words.
const score = (recordText, terms) => {
  const text = normalize(recordText);
  return terms.reduce((total, term) => total + (text.includes(term) ? (term.length > 5 ? 2 : 1) : 0), 0);
};

// Formats a single attraction row into a clean bullet-point line showing its location, category, description, and best season.
const attractionLine = (item) => {
  const where = [item.destination_name, item.district_name].filter(Boolean).join(", ");
  const details = [item.category, item.description, item.best_season ? `Best season: ${item.best_season}` : null]
    .filter(Boolean).join(" ");
  return `• ${item.attraction_name}${where ? ` (${where})` : ""}${details ? ` — ${details}` : ""}`;
};

// Takes the user's question, the synced travel catalog, and saved preferences, and returns a grounded plain-text answer.
export const buildCatalogFallbackAnswer = (question, catalog, preferences = {}) => {
  // Combine the question with any active destination preference so follow-up questions keep location context.
  const query = normalize(`${question} ${preferences.destination ?? ""}`);
  const districts = catalog.districts ?? [];
  const destinations = catalog.destinations ?? [];
  const attractions = catalog.attractions ?? [];
  const foods = catalog.food ?? [];
  const terms = tokenize(question);

  // Handle questions about local dishes, cuisine, or Nepali specialties using the food catalog.
  if (/\b(food|foods|dish|dishes|eat|meal|cuisine|thakali|momo|sekuwa|newari)\b/.test(query) && foods.length) {
    const matchedFoods = foods.filter((item) =>
      nameIsInQuery(query, item.destination_name) || nameIsInQuery(query, item.food_name)
    );
    const list = (matchedFoods.length ? matchedFoods : foods).slice(0, 6);
    if (list.length) {
      return `Local food specialties in the dataset:\n` + list.map((item) =>
        `• ${item.food_name} (${item.destination_name || "Local"} — ${item.food_type || item.meal_type || "Specialty"}): ${item.description || ""}`
      ).join("\n");
    }
  }

  // If the user asked about a specific attraction by name, return its location, description, and best season.
  const matchedAttractions = attractions.filter((item) => nameIsInQuery(query, item.attraction_name));
  if (matchedAttractions.length) {
    return matchedAttractions.slice(0, 5).map((item) =>
      `${item.attraction_name} is in ${[item.destination_name, item.district_name].filter(Boolean).join(", ")}. ${item.description || ""}${item.best_season ? ` Best season: ${item.best_season}.` : ""}`,
    ).join("\n\n");
  }

  // Check if the query names a known destination or district in the trained dataset.
  const matchedDestinations = destinations.filter((item) => nameIsInQuery(query, item.destination_name));
  const matchedDistricts = districts.filter((item) => nameIsInQuery(query, item.district_name));
  // If a destination matched, summarize it and list up to 8 top-ranked attractions there.
  if (matchedDestinations.length) {
    return matchedDestinations.slice(0, 3).map((destination) => {
      const district = destination.district_name || districts.find((item) => item.district_id === destination.district_id)?.district_name;
      const districtQuestion = /\b(?:district|province|located|where)\b/.test(query);
      const places = districtQuestion ? [] : attractions
        .filter((item) => normalize(item.destination_name) === normalize(destination.destination_name))
        .map((item, index) => ({ item, index, score: score(attractionText(item), terms) }))
        .sort((a, b) => b.score - a.score || a.index - b.index)
        .map(({ item }) => attractionLine(item))
        .slice(0, 8);
      return `${destination.destination_name}${district ? ` is in ${district}` : ""}${destination.destination_type ? ` (${destination.destination_type})` : ""}. ${destination.description || ""}${destination.recommended_days ? ` Recommended time: ${destination.recommended_days}.` : ""}${places.length ? `\n\nAttractions in the dataset:\n${places.join("\n")}` : ""}`;
    }).join("\n\n");
  }

  // If a district matched, describe the district, its destinations, and up to 8 matching attractions.
  if (matchedDistricts.length) {
    return matchedDistricts.map((district) => {
      const places = destinations.filter((item) => normalize(item.district_name) === normalize(district.district_name));
      const attractionsInDistrict = attractions
        .filter((item) => normalize(item.district_name) === normalize(district.district_name))
        .map((item, index) => ({ item, index, score: score(attractionText(item), terms) }))
        .sort((a, b) => b.score - a.score || a.index - b.index)
        .map(({ item }) => item)
        .slice(0, 8);
      return `${district.district_name}${district.province ? ` is in ${district.province} Province` : ""}. ${district.description || ""}\n\nDestinations in the dataset: ${places.map((item) => item.destination_name).join(", ") || "No destination rows are listed."}${attractionsInDistrict.length ? `\n\nAttractions:\n${attractionsInDistrict.map(attractionLine).join("\n")}` : ""}`;
    }).join("\n\n");
  }

  // Handle broad overview questions asking for all supported districts, destinations, or attractions in the dataset.
  const broad = /\b(all|every|available|supported|trained|list|dataset|data)\b/.test(query);
  if (broad && /\bdistricts?\b/.test(query)) {
    return `The trained districts are: ${districts.map((item) => item.district_name).join(", ")}. The dataset contains ${districts.length} districts, ${destinations.length} destinations, and ${attractions.length} attractions.`;
  }
  if (broad && /\bdestinations?\b/.test(query)) {
    const grouped = districts.map((district) => {
      const names = destinations.filter((item) => normalize(item.district_name) === normalize(district.district_name)).map((item) => item.destination_name);
      return names.length ? `${district.district_name}: ${names.join(", ")}` : null;
    }).filter(Boolean);
    return `The trained dataset has ${destinations.length} destinations across ${districts.length} districts:\n${grouped.join("\n")}`;
  }
  if (broad && /\battractions?\b/.test(query)) {
    const grouped = districts.map((district) => {
      const entries = attractions.filter((item) => normalize(item.district_name) === normalize(district.district_name));
      return entries.length
        ? `${district.district_name} (${entries.length}): ${entries.slice(0, 5).map((item) => item.attraction_name).join(", ")}`
        : null;
    }).filter(Boolean);
    return `The trained catalog contains ${attractions.length} attractions across ${districts.length} districts. Here are examples from each district:\n${grouped.join("\n")}`;
  }

  // Otherwise rank all attractions by keyword overlap and return the top matches if any score above zero.
  const ranked = attractions
    .map((item, index) => ({ item, index, score: score(attractionText(item), terms) }))
    .sort((a, b) => b.score - a.score || a.index - b.index);
  const relevant = ranked.filter((item) => item.score > 0).slice(0, 8).map(({ item }) => item);
  if (relevant.length) {
    return `I found these trained dataset entries related to your question:\n${relevant.map(attractionLine).join("\n")}`;
  }

  // Final safe fallback explaining what the trained catalog covers when no specific match was found.
  return `The trained catalog contains ${districts.length} districts, ${destinations.length} destinations, and ${attractions.length} attractions. Supported districts include ${districts.map((item) => item.district_name).join(", ")}. I don’t see that specific detail in the catalog.`;
};
