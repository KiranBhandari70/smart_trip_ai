// Geocoding service that converts Nepal place names into GPS latitude and longitude coordinates.
// First checks a fast offline dictionary of trained Nepal destinations (with phonetic and fuzzy matching),
// and falls back to the external Photon OpenStreetMap API restricted to Nepal's geographic bounding box.

import axios from "axios";
import {
  extractSupportedDestination,
  nepaliPhoneticKey,
  stringSimilarity,
  TRAINED_DISTRICTS,
} from "../../data/trainedDistricts.js";

// Geographic latitude and longitude bounding box covering the territory of Nepal.
const NEPAL_MIN_LAT = 26.3;
const NEPAL_MAX_LAT = 30.5;
const NEPAL_MIN_LON = 80.0;
const NEPAL_MAX_LON = 88.3;

// Offline lookup dictionary mapping lowercase Nepal destination names and trekking hubs to verified GPS coordinates.
const LOCAL_NEPAL_COORDINATES = {
  // Verified GPS coordinates for Kaski district, Pokhara, Annapurna treks, and surrounding hill villages.
  kaski: { latitude: 28.2096, longitude: 83.9856, name: "Kaski" },
  pokhara: { latitude: 28.2096, longitude: 83.9856, name: "Pokhara" },
  "annapurna base camp": { latitude: 28.53, longitude: 83.878, name: "Annapurna Base Camp" },
  abc: { latitude: 28.53, longitude: 83.878, name: "Annapurna Base Camp" },
  "annapurna sanctuary": { latitude: 28.53, longitude: 83.878, name: "Annapurna Base Camp" },
  "machhapuchhre base camp": { latitude: 28.5255, longitude: 83.908, name: "Machhapuchhre Base Camp" },
  mbc: { latitude: 28.5255, longitude: 83.908, name: "Machhapuchhre Base Camp" },
  "mardi himal": { latitude: 28.4744, longitude: 83.9272, name: "Mardi Himal" },
  "mardi himal base camp": { latitude: 28.4744, longitude: 83.9272, name: "Mardi Himal" },
  "mardi high camp": { latitude: 28.452, longitude: 83.922, name: "Mardi Himal" },
  ghandruk: { latitude: 28.3769, longitude: 83.8097, name: "Ghandruk" },
  chhomrong: { latitude: 28.4189, longitude: 83.8211, name: "Chhomrong & Jhinu Danda" },
  "chhomrong & jhinu danda": { latitude: 28.4189, longitude: 83.8211, name: "Chhomrong & Jhinu Danda" },
  "jhinu danda": { latitude: 28.407, longitude: 83.825, name: "Chhomrong & Jhinu Danda" },
  dhampus: { latitude: 28.3106, longitude: 83.8569, name: "Dhampus & Australian Camp" },
  "dhampus & australian camp": { latitude: 28.3106, longitude: 83.8569, name: "Dhampus & Australian Camp" },
  "australian camp": { latitude: 28.304, longitude: 83.838, name: "Dhampus & Australian Camp" },
  sikles: { latitude: 28.3586, longitude: 84.1047, name: "Sikles & Kapuche Lake" },
  "sikles & kapuche lake": { latitude: 28.3586, longitude: 84.1047, name: "Sikles & Kapuche Lake" },
  "kapuche lake": { latitude: 28.445, longitude: 84.118, name: "Sikles & Kapuche Lake" },
  "khumai danda": { latitude: 28.397, longitude: 83.935, name: "Khumai Danda & Korchan" },
  "khumai danda & korchan": { latitude: 28.397, longitude: 83.935, name: "Khumai Danda & Korchan" },
  "kori danda": { latitude: 28.42, longitude: 84.115, name: "Kori Danda & Tangting" },
  "kori danda & tangting": { latitude: 28.42, longitude: 84.115, name: "Kori Danda & Tangting" },
  tangting: { latitude: 28.345, longitude: 84.092, name: "Kori Danda & Tangting" },
  pumdikot: { latitude: 28.1872, longitude: 83.9278, name: "Pumdikot & World Peace Pagoda Ridge" },
  "pumdikot & world peace pagoda ridge": { latitude: 28.1872, longitude: 83.9278, name: "Pumdikot & World Peace Pagoda Ridge" },
  "lwang ghalel": { latitude: 28.338, longitude: 83.882, name: "Lwang Ghalel & Astam Village" },
  "lwang ghalel & astam village": { latitude: 28.338, longitude: 83.882, name: "Lwang Ghalel & Astam Village" },
  landruk: { latitude: 28.3711, longitude: 83.8289, name: "Landruk & Tadapani" },
  "landruk & tadapani": { latitude: 28.3711, longitude: 83.8289, name: "Landruk & Tadapani" },
  tadapani: { latitude: 28.396, longitude: 83.766, name: "Landruk & Tadapani" },
  sarangkot: { latitude: 28.2417, longitude: 83.9667, name: "Sarangkot" },
  "begnas lake": { latitude: 28.1739, longitude: 84.0973, name: "Begnas Lake" },
  "rupa lake": { latitude: 28.1538, longitude: 84.1139, name: "Rupa Lake" },
  kaskikot: { latitude: 28.258, longitude: 83.9044, name: "Kaskikot" },
  naudanda: { latitude: 28.315, longitude: 83.851, name: "Naudanda" },
  ghalchowk: { latitude: 28.33, longitude: 83.93, name: "Ghalchowk" },
  sirubari: { latitude: 28.1315, longitude: 83.7595, name: "Sirubari" },
  panchase: { latitude: 28.2339, longitude: 83.8522, name: "Panchase" },

  // Verified GPS coordinates for Kathmandu district landmarks, heritage stupas, temples, and valley rim hikes.
  kathmandu: { latitude: 27.7172, longitude: 85.324, name: "Kathmandu" },
  "kathmandu durbar square": { latitude: 27.704, longitude: 85.307, name: "Kathmandu Durbar Square" },
  thamel: { latitude: 27.7154, longitude: 85.3123, name: "Thamel" },
  "boudhanath stupa": { latitude: 27.7215, longitude: 85.362, name: "Boudhanath Stupa" },
  boudhanath: { latitude: 27.7215, longitude: 85.362, name: "Boudhanath Stupa" },
  "swayambhunath stupa": { latitude: 27.7149, longitude: 85.2903, name: "Swayambhunath Stupa" },
  "pashupatinath temple": { latitude: 27.7106, longitude: 85.3486, name: "Pashupatinath Temple" },
  "garden of dreams": { latitude: 27.7147, longitude: 85.3159, name: "Garden of Dreams" },
  "narayanhiti palace museum": { latitude: 27.7139, longitude: 85.3181, name: "Narayanhiti Palace Museum" },
  kirtipur: { latitude: 27.6774, longitude: 85.2769, name: "Kirtipur" },
  "chandragiri hills": { latitude: 27.6667, longitude: 85.2167, name: "Chandragiri Hills" },
  "shivapuri nagarjun national park": { latitude: 27.7833, longitude: 85.3833, name: "Shivapuri Nagarjun National Park" },
  "budhanilkantha temple": { latitude: 27.7833, longitude: 85.3667, name: "Budhanilkantha Temple" },
  "chabahil stupa": { latitude: 27.7167, longitude: 85.3467, name: "Chabahil Stupa" },
  "dakshinkali temple": { latitude: 27.5833, longitude: 85.2833, name: "Dakshinkali Temple" },
  "freak street (jhochhen)": { latitude: 27.7028, longitude: 85.3072, name: "Freak Street (Jhochhen)" },
  "asan bazaar": { latitude: 27.7058, longitude: 85.3105, name: "Asan Bazaar" },
  "sundarijal & chisapani": { latitude: 27.7725, longitude: 85.4264, name: "Sundarijal & Chisapani" },
  sundarijal: { latitude: 27.7725, longitude: 85.4264, name: "Sundarijal & Chisapani" },
  "sankhu & bajrayogini": { latitude: 27.7314, longitude: 85.4628, name: "Sankhu & Bajrayogini" },
  sankhu: { latitude: 27.7314, longitude: 85.4628, name: "Sankhu & Bajrayogini" },
  "pharping & champadevi hill": { latitude: 27.6167, longitude: 85.2833, name: "Pharping & Champadevi Hill" },
  pharping: { latitude: 27.6167, longitude: 85.2833, name: "Pharping & Champadevi Hill" },
  "chobhar gorge & taudaha lake": { latitude: 27.6517, longitude: 85.2939, name: "Chobhar Gorge & Taudaha Lake" },
  chobhar: { latitude: 27.6517, longitude: 85.2939, name: "Chobhar Gorge & Taudaha Lake" },
  "dahachok & white gumba": { latitude: 27.712, longitude: 85.235, name: "Dahachok & White Gumba" },
  dahachok: { latitude: 27.712, longitude: 85.235, name: "Dahachok & White Gumba" },

  // Verified GPS coordinates for Chitwan district safari zones, river towns, lakes, and hill trails.
  chitwan: { latitude: 27.5833, longitude: 84.5167, name: "Chitwan" },
  sauraha: { latitude: 27.5833, longitude: 84.5167, name: "Sauraha" },
  "kasara (chitwan national park headquarters)": { latitude: 27.5822, longitude: 84.3667, name: "Kasara" },
  "bishazari tal (beeshazar / twenty thousand lakes)": { latitude: 27.6181, longitude: 84.4364, name: "Bishazari Tal" },
  "devghat dham": { latitude: 27.6608, longitude: 84.3844, name: "Devghat Dham" },
  meghauli: { latitude: 27.5325, longitude: 84.1866, name: "Meghauli" },
  "amaltari-barauli": { latitude: 27.618, longitude: 84.15, name: "Amaltari-Barauli" },
  bharatpur: { latitude: 27.6833, longitude: 84.4333, name: "Bharatpur" },
  "siraichuli hill (shaktikhor)": { latitude: 27.73, longitude: 84.67, name: "Siraichuli Hill" },
  "barandabhar forest corridor": { latitude: 27.65, longitude: 84.46, name: "Barandabhar Forest Corridor" },
  "madi valley & someshwor": { latitude: 27.46, longitude: 84.31, name: "Madi Valley & Someshwor" },
  madi: { latitude: 27.46, longitude: 84.31, name: "Madi Valley & Someshwor" },
  "upardangadhi & chepang hill trail": { latitude: 27.776, longitude: 84.568, name: "Upardangadhi & Chepang Hill Trail" },
  upardangadhi: { latitude: 27.776, longitude: 84.568, name: "Upardangadhi & Chepang Hill Trail" },
  "jalbire waterfall & kurintar": { latitude: 27.801, longitude: 84.469, name: "Jalbire Waterfall & Kurintar" },
  "patihani & jagatpur": { latitude: 27.558, longitude: 84.335, name: "Patihani & Jagatpur" },

  // Verified GPS coordinates for Lalitpur (Patan) heritage towns, botanical gardens, and southern hill trails.
  lalitpur: { latitude: 27.6588, longitude: 85.3247, name: "Lalitpur" },
  patan: { latitude: 27.673, longitude: 85.325, name: "Patan" },
  yala: { latitude: 27.673, longitude: 85.325, name: "Yala" },
  "jawalakhel-pulchowk": { latitude: 27.673, longitude: 85.314, name: "Jawalakhel-Pulchowk" },
  bungamati: { latitude: 27.62, longitude: 85.3, name: "Bungamati" },
  khokana: { latitude: 27.639, longitude: 85.3, name: "Khokana" },
  godawari: { latitude: 27.6, longitude: 85.37, name: "Godawari" },
  chapagaun: { latitude: 27.61, longitude: 85.32, name: "Chapagaun" },
  thecho: { latitude: 27.62, longitude: 85.32, name: "Thecho" },
  sunakothi: { latitude: 27.64, longitude: 85.32, name: "Sunakothi" },
  harisiddhi: { latitude: 27.638, longitude: 85.338, name: "Harisiddhi" },
  lubhu: { latitude: 27.633, longitude: 85.383, name: "Lubhu" },
  "phulchoki hill": { latitude: 27.5711, longitude: 85.4056, name: "Phulchoki Hill" },
  phulchoki: { latitude: 27.5711, longitude: 85.4056, name: "Phulchoki Hill" },
  "lakuri bhanjyang & lamatar": { latitude: 27.614, longitude: 85.415, name: "Lakuri Bhanjyang & Lamatar" },
  "lele, tika bhairab & bhattedanda": { latitude: 27.567, longitude: 85.335, name: "Lele, Tika Bhairab & Bhattedanda" },
  "gotikhel & simba falls": { latitude: 27.495, longitude: 85.375, name: "Gotikhel & Simba Falls" },

  // Verified GPS coordinates for Bhaktapur squares, Changu Narayan, Nagarkot, Thimi, and nearby ridges.
  bhaktapur: { latitude: 27.672, longitude: 85.4281, name: "Bhaktapur" },
  "bhaktapur durbar square": { latitude: 27.672, longitude: 85.4281, name: "Bhaktapur Durbar Square" },
  "taumadhi square": { latitude: 27.6714, longitude: 85.4286, name: "Taumadhi Square" },
  "dattatreya square": { latitude: 27.672, longitude: 85.437, name: "Dattatreya Square" },
  "pottery square (talako tole)": { latitude: 27.67, longitude: 85.426, name: "Pottery Square" },
  "changu narayan": { latitude: 27.7163, longitude: 85.4279, name: "Changu Narayan" },
  nagarkot: { latitude: 27.717, longitude: 85.52, name: "Nagarkot" },
  suryabinayak: { latitude: 27.654, longitude: 85.428, name: "Suryabinayak" },
  "madhyapur thimi": { latitude: 27.68, longitude: 85.387, name: "Madhyapur Thimi" },
  bode: { latitude: 27.692, longitude: 85.382, name: "Bode" },
  "ranikot, ghyampedanda & pilot baba": { latitude: 27.628, longitude: 85.432, name: "Ranikot, Ghyampedanda & Pilot Baba" },
  "sanga (kailashnath mahadev)": { latitude: 27.6439, longitude: 85.4744, name: "Sanga (Kailashnath Mahadev)" },
  sanga: { latitude: 27.6439, longitude: 85.4744, name: "Sanga (Kailashnath Mahadev)" },
  "doleshwor mahadev (sipadole)": { latitude: 27.638, longitude: 85.446, name: "Doleshwor Mahadev (Sipadole)" },

  // Verified GPS coordinates for Lower and Upper Mustang towns, Muktinath, Lo Manthang, and sky caves.
  mustang: { latitude: 28.7806, longitude: 83.7225, name: "Mustang" },
  jomsom: { latitude: 28.7806, longitude: 83.7225, name: "Jomsom" },
  marpha: { latitude: 28.7537, longitude: 83.6861, name: "Marpha" },
  tukuche: { latitude: 28.7085, longitude: 83.6443, name: "Tukuche" },
  thini: { latitude: 28.7649, longitude: 83.7082, name: "Thini" },
  kagbeni: { latitude: 28.8372, longitude: 83.7838, name: "Kagbeni" },
  jharkot: { latitude: 28.8192, longitude: 83.8485, name: "Jharkot" },
  muktinath: { latitude: 28.8174, longitude: 83.8702, name: "Muktinath" },
  ghami: { latitude: 29.0631, longitude: 83.8734, name: "Ghami" },
  "tsarang (charang)": { latitude: 29.0928, longitude: 83.9337, name: "Tsarang (Charang)" },
  "lo manthang": { latitude: 29.1829, longitude: 83.9569, name: "Lo Manthang" },
  "dhumba lake & kuchab terenga": { latitude: 28.758, longitude: 83.711, name: "Dhumba Lake & Kuchab Terenga" },
  "dhumba lake": { latitude: 28.758, longitude: 83.711, name: "Dhumba Lake & Kuchab Terenga" },
  "kalopani, lete & titi lake": { latitude: 28.641, longitude: 83.601, name: "Kalopani, Lete & Titi Lake" },
  kalopani: { latitude: 28.641, longitude: 83.601, name: "Kalopani, Lete & Titi Lake" },
  lete: { latitude: 28.636, longitude: 83.61, name: "Kalopani, Lete & Titi Lake" },
  "titi lake": { latitude: 28.65, longitude: 83.618, name: "Kalopani, Lete & Titi Lake" },
  "lupra (lubra) bon village": { latitude: 28.805, longitude: 83.792, name: "Lupra (Lubra) Bon Village" },
  lupra: { latitude: 28.805, longitude: 83.792, name: "Lupra (Lubra) Bon Village" },
  "chhoser sky caves & kora la border": { latitude: 29.228, longitude: 83.972, name: "Chhoser Sky Caves & Kora La Border" },
  chhoser: { latitude: 29.228, longitude: 83.972, name: "Chhoser Sky Caves & Kora La Border" },
  "kora la": { latitude: 29.32, longitude: 83.988, name: "Chhoser Sky Caves & Kora La Border" },

  // Verified GPS coordinates for Ilam tea gardens, Mai Pokhari, Shree Antu, Sandakpur, and eastern viewpoints.
  ilam: { latitude: 26.9094, longitude: 87.9282, name: "Ilam" },
  illam: { latitude: 26.9094, longitude: 87.9282, name: "Ilam" },
  "ilam bazaar": { latitude: 26.9083, longitude: 87.9264, name: "Ilam Bazaar" },
  bhaludhunga: { latitude: 26.9242, longitude: 87.9185, name: "Bhaludhunga" },
  baldhunga: { latitude: 26.9242, longitude: 87.9185, name: "Bhaludhunga" },
  "bhalu dhunga": { latitude: 26.9242, longitude: 87.9185, name: "Bhaludhunga" },
  "bal dhunga": { latitude: 26.9242, longitude: 87.9185, name: "Bhaludhunga" },
  "mai pokhari": { latitude: 27.0069, longitude: 87.93, name: "Mai Pokhari" },
  maipokhari: { latitude: 27.0069, longitude: 87.93, name: "Mai Pokhari" },
  kanyam: { latitude: 26.8686, longitude: 88.0672, name: "Kanyam" },
  "fikkal (phikkal bazar)": { latitude: 26.8931, longitude: 88.0689, name: "Fikkal (Phikkal Bazar)" },
  fikkal: { latitude: 26.8931, longitude: 88.0689, name: "Fikkal (Phikkal Bazar)" },
  phikkal: { latitude: 26.8931, longitude: 88.0689, name: "Fikkal (Phikkal Bazar)" },
  "shree antu danda": { latitude: 26.9158, longitude: 88.1172, name: "Shree Antu Danda" },
  "shree antu": { latitude: 26.9158, longitude: 88.1172, name: "Shree Antu Danda" },
  "antu danda": { latitude: 26.9158, longitude: 88.1172, name: "Shree Antu Danda" },
  sandakpur: { latitude: 27.1058, longitude: 88.0017, name: "Sandakpur" },
  sandakphu: { latitude: 27.1058, longitude: 88.0017, name: "Sandakpur" },
  chhintapu: { latitude: 27.0833, longitude: 87.9167, name: "Chhintapu" },
  "deumai (gajurmukhi & siddhithumka)": { latitude: 26.95, longitude: 87.7833, name: "Deumai" },
  deumai: { latitude: 26.95, longitude: 87.7833, name: "Deumai" },
  gajurmukhi: { latitude: 26.95, longitude: 87.7833, name: "Deumai" },
  siddhithumka: { latitude: 26.915, longitude: 87.845, name: "Deumai" },
  "hangetham & choyatar": { latitude: 27.0333, longitude: 87.9833, name: "Hangetham & Choyatar" },
  hangetham: { latitude: 27.0333, longitude: 87.9833, name: "Hangetham & Choyatar" },
  choyatar: { latitude: 27.0333, longitude: 87.9833, name: "Hangetham & Choyatar" },
  "pashupatinagar & karfok": { latitude: 26.935, longitude: 88.125, name: "Pashupatinagar & Karfok" },
  pashupatinagar: { latitude: 26.935, longitude: 88.125, name: "Pashupatinagar & Karfok" },
  karfok: { latitude: 26.905, longitude: 88.082, name: "Pashupatinagar & Karfok" },
  "panitar tea garden & todke waterfall": { latitude: 26.93, longitude: 87.81, name: "Panitar Tea Garden & Todke Waterfall" },
  panitar: { latitude: 26.93, longitude: 87.81, name: "Panitar Tea Garden & Todke Waterfall" },
  "todke waterfall": { latitude: 26.985, longitude: 87.895, name: "Panitar Tea Garden & Todke Waterfall" },
  mangalbare: { latitude: 26.93, longitude: 87.81, name: "Panitar Tea Garden & Todke Waterfall" },
};

// Checks whether a pair of latitude and longitude coordinates lies inside Nepal's geographic boundaries.
const isWithinNepalBounds = (lat, lon) =>
  Number.isFinite(lat) &&
  Number.isFinite(lon) &&
  lat >= NEPAL_MIN_LAT &&
  lat <= NEPAL_MAX_LAT &&
  lon >= NEPAL_MIN_LON &&
  lon <= NEPAL_MAX_LON;

// Resolves a normalized place query against `LOCAL_NEPAL_COORDINATES` using exact, alias, phonetic, and fuzzy matching.
const matchLocalCoordinates = (normalized) => {
  // Step 1: Check for an immediate exact key match in the local coordinate dictionary.
  if (LOCAL_NEPAL_COORDINATES[normalized]) {
    return LOCAL_NEPAL_COORDINATES[normalized];
  }
  // Step 2: Map known district aliases to their canonical display name and check the dictionary again.
  const canonical = extractSupportedDestination(normalized);
  if (canonical) {
    const canonicalKey = canonical.toLowerCase();
    if (LOCAL_NEPAL_COORDINATES[canonicalKey]) {
      return LOCAL_NEPAL_COORDINATES[canonicalKey];
    }
  }
  // Step 3: Compute the Nepali phonetic key so Romanized spelling variations (like "Boudha" vs "Bouddha") still match.
  const queryPk = nepaliPhoneticKey(normalized);
  if (!queryPk) return null;

  for (const [key, entry] of Object.entries(LOCAL_NEPAL_COORDINATES)) {
    if (nepaliPhoneticKey(key) === queryPk) {
      return entry;
    }
  }

  // Step 4: Check phonetic keys across every trained district alias and resolve to its parent coordinate entry.
  for (const district of TRAINED_DISTRICTS) {
    for (const alias of district.aliases) {
      if (nepaliPhoneticKey(alias) === queryPk) {
        const mapped = (extractSupportedDestination(alias) || district.name).toLowerCase();
        if (LOCAL_NEPAL_COORDINATES[mapped]) {
          return LOCAL_NEPAL_COORDINATES[mapped];
        }
        if (LOCAL_NEPAL_COORDINATES[district.name.toLowerCase()]) {
          return LOCAL_NEPAL_COORDINATES[district.name.toLowerCase()];
        }
      }
    }
  }

  // Step 5: For longer place names, use Levenshtein similarity (>= 0.82) to tolerate minor user typos.
  if (queryPk.length >= 5) {
    let bestEntry = null;
    let bestScore = 0;
    for (const [key, entry] of Object.entries(LOCAL_NEPAL_COORDINATES)) {
      const keyPk = nepaliPhoneticKey(key);
      if (keyPk.length < 5 || keyPk[0] !== queryPk[0] || Math.abs(keyPk.length - queryPk.length) > 3) {
        continue;
      }
      const score = stringSimilarity(queryPk, keyPk);
      if (score >= 0.82 && score > bestScore) {
        bestScore = score;
        bestEntry = entry;
      }
    }
    for (const district of TRAINED_DISTRICTS) {
      for (const alias of district.aliases) {
        const aliasPk = nepaliPhoneticKey(alias);
        if (aliasPk.length < 5 || aliasPk[0] !== queryPk[0] || Math.abs(aliasPk.length - queryPk.length) > 3) {
          continue;
        }
        const score = stringSimilarity(queryPk, aliasPk);
        if (score >= 0.82 && score > bestScore) {
          const mapped = (extractSupportedDestination(alias) || district.name).toLowerCase();
          const entry =
            LOCAL_NEPAL_COORDINATES[mapped] || LOCAL_NEPAL_COORDINATES[district.name.toLowerCase()];
          if (entry) {
            bestScore = score;
            bestEntry = entry;
          }
        }
      }
    }
    if (bestEntry) return bestEntry;
  }
  return null;
};

// Filters external Photon OpenStreetMap search results so broad country/region hits or non-Nepal places are rejected.
const photonFeatureMatchesQuery = (normalizedQuery, properties = {}) => {
  // Reject broad administrative areas (whole country or region) and results outside Nepal (`countrycode !== "NP"`).
  const osmValue = String(properties.osm_value || properties.type || "").toLowerCase();
  if (["country", "state", "region", "continent"].includes(osmValue)) {
    return false;
  }
  const countryCode = String(properties.countrycode || "NP").toUpperCase();
  if (countryCode && countryCode !== "NP") {
    return false;
  }
  const featName = String(properties.name || properties.locality || "")
    .trim()
    .toLowerCase();
  if (!featName || featName === "nepal") {
    return false;
  }
  // Avoid accidentally returning generic "Kathmandu" when the traveler searched for a completely different town.
  if (featName === "kathmandu" && !normalizedQuery.includes("kathmandu") && !normalizedQuery.includes("ktm")) {
    return false;
  }
  // Accept direct substring matches or strong Nepali phonetic similarity (>= 0.74).
  if (featName.includes(normalizedQuery) || normalizedQuery.includes(featName)) {
    return true;
  }
  const queryPk = nepaliPhoneticKey(normalizedQuery);
  const featPk = nepaliPhoneticKey(featName);
  if (queryPk && featPk) {
    if (queryPk.includes(featPk) || featPk.includes(queryPk)) return true;
    if (stringSimilarity(queryPk, featPk) >= 0.74) return true;
  }
  return false;
};

// Main exported geocoder: normalizes a place name, checks offline Nepal coordinates first, and queries Photon API as fallback.
export const getCoordinates = async (query) => {
  // Clean whitespace, lowercase the text, and strip any trailing ", Nepal" suffix.
  const normalized = String(query || "")
    .trim()
    .toLowerCase()
    .replace(/,\s*nepal$/i, "")
    .replace(/\s+/g, " ")
    .trim();
  if (!normalized) return null;

  // Return immediately if our offline Nepal coordinate lookup finds a match.
  const localHit = matchLocalCoordinates(normalized);
  if (localHit) {
    return {
      ...localHit,
      country: "Nepal",
    };
  }

  // Generate aspirated Nepali consonant spelling variants (e.g., "baktapur" -> "bhaktapur") to improve Photon search recall.
  const searchVariants = [normalized];
  for (const [prefix, aspirated] of [
    ["b", "bh"],
    ["d", "dh"],
    ["g", "gh"],
    ["k", "kh"],
    ["p", "ph"],
    ["c", "chh"],
  ]) {
    if (normalized.startsWith(prefix) && !normalized.startsWith(aspirated)) {
      searchVariants.push(aspirated + normalized.slice(prefix.length));
    }
  }

  // Query the Photon OpenStreetMap geocoding API bounded to Nepal and return the first verified coordinate match.
  for (const searchQ of searchVariants.slice(0, 3)) {
    try {
      const response = await axios.get("https://photon.komoot.io/api/", {
        params: {
          q: searchQ,
          limit: 5,
          bbox: `${NEPAL_MIN_LON},${NEPAL_MIN_LAT},${NEPAL_MAX_LON},${NEPAL_MAX_LAT}`,
        },
        timeout: 4000,
      });

      const features = response.data?.features || [];
      for (const feature of features) {
        const coords = feature?.geometry?.coordinates || [];
        const [longitude, latitude] = coords;
        // Confirm the returned point is inside Nepal's bounding box and matches the user's place name.
        if (isWithinNepalBounds(latitude, longitude) && photonFeatureMatchesQuery(normalized, feature.properties)) {
          return {
            latitude,
            longitude,
            name: feature.properties?.name || String(query).trim(),
            country: feature.properties?.country || "Nepal",
          };
        }
      }
    } catch (error) {
      // Log network or timeout failures and continue trying remaining spelling variants before returning null.
      console.error("Geocoding Error:", error.message);
    }
  }
  return null;
};
