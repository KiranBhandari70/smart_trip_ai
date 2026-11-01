const normalize = (value = "") => String(value).toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
const STOP_WORDS = new Set([
  "what", "which", "where", "when", "would", "could", "should", "tell", "show",
  "give", "find", "list", "about", "there", "their", "from", "with", "that",
  "this", "have", "does", "best", "good", "please", "near", "visit", "travel",
  "attraction", "attractions", "destination", "destinations", "district", "districts",
  "place", "places", "things", "thing", "explore", "recommend", "suggest",
]);

const tokenize = (value) => normalize(value)
  .split(/\s+/)
  .filter((word) => word.length > 2 && !STOP_WORDS.has(word));

const nameIsInQuery = (query, name) => {
  const normalizedName = normalize(name);
  return normalizedName.length >= 3 && ` ${query} `.includes(` ${normalizedName} `);
};

const attractionText = (attraction) => [
  attraction.attraction_name,
  attraction.category,
  attraction.description,
  attraction.best_season,
  attraction.destination_name,
  attraction.district_name,
].join(" ");

const score = (recordText, terms) => {
  const text = normalize(recordText);
  return terms.reduce((total, term) => total + (text.includes(term) ? (term.length > 5 ? 2 : 1) : 0), 0);
};

const attractionLine = (item) => {
  const where = [item.destination_name, item.district_name].filter(Boolean).join(", ");
  const details = [item.category, item.description, item.best_season ? `Best season: ${item.best_season}` : null]
    .filter(Boolean).join(" ");
  return `• ${item.attraction_name}${where ? ` (${where})` : ""}${details ? ` — ${details}` : ""}`;
};

/** Deterministic, dataset-only answer used when an LLM is unavailable or rate-limited. */
export const buildCatalogFallbackAnswer = (question, catalog, preferences = {}) => {
  const query = normalize(`${question} ${preferences.destination ?? ""}`);
  const districts = catalog.districts ?? [];
  const destinations = catalog.destinations ?? [];
  const attractions = catalog.attractions ?? [];
  const foods = catalog.food ?? [];
  const terms = tokenize(question);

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

  const matchedAttractions = attractions.filter((item) => nameIsInQuery(query, item.attraction_name));
  if (matchedAttractions.length) {
    return matchedAttractions.slice(0, 5).map((item) =>
      `${item.attraction_name} is in ${[item.destination_name, item.district_name].filter(Boolean).join(", ")}. ${item.description || ""}${item.best_season ? ` Best season: ${item.best_season}.` : ""}`,
    ).join("\n\n");
  }

  const matchedDestinations = destinations.filter((item) => nameIsInQuery(query, item.destination_name));
  const matchedDistricts = districts.filter((item) => nameIsInQuery(query, item.district_name));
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

  const ranked = attractions
    .map((item, index) => ({ item, index, score: score(attractionText(item), terms) }))
    .sort((a, b) => b.score - a.score || a.index - b.index);
  const relevant = ranked.filter((item) => item.score > 0).slice(0, 8).map(({ item }) => item);
  if (relevant.length) {
    return `I found these trained dataset entries related to your question:\n${relevant.map(attractionLine).join("\n")}`;
  }

  return `The trained catalog contains ${districts.length} districts, ${destinations.length} destinations, and ${attractions.length} attractions. Supported districts include ${districts.map((item) => item.district_name).join(", ")}. I don’t see that specific detail in the catalog.`;
};
