"""Geographic boundary polygons and comprehensive place gazetteer for SmartTrip's 7 trained districts."""

from __future__ import annotations

import json
import math
import re
from typing import Any, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen


# Nepal geographic bounding box
NEPAL_MIN_LAT = 26.30
NEPAL_MAX_LAT = 30.50
NEPAL_MIN_LON = 80.00
NEPAL_MAX_LON = 88.30


TRAINED_DISTRICT_META: dict[str, dict[str, Any]] = {
    "d001": {
        "district_id": "d001",
        "district_name": "Kaski",
        "province": "Gandaki",
        "hub_name": "Pokhara",
        "default_destination_id": "dest001",
        "latitude": 28.2096,
        "longitude": 83.9856,
        "hotel_cities": [
            "pokhara",
            "phewa lake",
            "sarangkot",
            "dhampus",
            "lakhnath",
            "lekhnath",
            "kaski",
        ],
    },
    "d002": {
        "district_id": "d002",
        "district_name": "Kathmandu",
        "province": "Bagmati",
        "hub_name": "Kathmandu",
        "default_destination_id": "dest010",
        "latitude": 27.7172,
        "longitude": 85.3240,
        "hotel_cities": ["kathmandu"],
    },
    "d003": {
        "district_id": "d003",
        "district_name": "Chitwan",
        "province": "Bagmati",
        "hub_name": "Sauraha",
        "default_destination_id": "dest025",
        "latitude": 27.5833,
        "longitude": 84.5167,
        "hotel_cities": [
            "chitwan",
            "sauraha",
            "bharatpur",
            "meghauli",
            "darechok",
        ],
    },
    "d004": {
        "district_id": "d004",
        "district_name": "Lalitpur",
        "province": "Bagmati",
        "hub_name": "Patan",
        "default_destination_id": "dest034",
        "latitude": 27.6730,
        "longitude": 85.3250,
        "hotel_cities": ["patan", "lalitpur"],
    },
    "d005": {
        "district_id": "d005",
        "district_name": "Bhaktapur",
        "province": "Bagmati",
        "hub_name": "Bhaktapur",
        "default_destination_id": "dest044",
        "latitude": 27.6720,
        "longitude": 85.4281,
        "hotel_cities": ["bhaktapur", "nagarkot"],
    },
    "d006": {
        "district_id": "d006",
        "district_name": "Mustang",
        "province": "Gandaki",
        "hub_name": "Jomsom",
        "default_destination_id": "dest053",
        "latitude": 28.7806,
        "longitude": 83.7225,
        "hotel_cities": ["jomsom", "muktinath", "mustang"],
    },
    "d007": {
        "district_id": "d007",
        "district_name": "Ilam",
        "province": "Koshi",
        "hub_name": "Ilam Bazaar",
        "default_destination_id": "dest063",
        "latitude": 26.9083,
        "longitude": 87.9264,
        "hotel_cities": ["ilam"],
    },
}


# Multi-vertex district boundary polygons: list of (latitude, longitude) vertices
DISTRICT_POLYGONS: dict[str, list[tuple[float, float]]] = {
    # D001: Kaski District (Pokhara Valley up to Annapurna Sanctuary / ABC / MBC / Mardi / Sikles / Kapuche)
    "d001": [
        (28.060, 83.720),
        (28.250, 83.700),
        (28.450, 83.730),
        (28.620, 83.800),
        (28.640, 83.980),
        (28.560, 84.180),
        (28.350, 84.240),
        (28.120, 84.200),
        (28.060, 84.000),
    ],
    # D002: Kathmandu District
    "d002": [
        (27.565, 85.245),
        (27.635, 85.185),
        (27.740, 85.190),
        (27.825, 85.310),
        (27.820, 85.475),
        (27.740, 85.535),
        (27.715, 85.418),
        (27.685, 85.370),
        (27.688, 85.298),
        (27.640, 85.278),
    ],
    # D003: Chitwan District (Madi, Sauraha, Bharatpur, Meghauli, Devghat, Kurintar, Lothar)
    "d003": [
        (27.330, 84.100),
        (27.520, 84.080),
        (27.680, 84.350),
        (27.900, 84.520),
        (27.860, 84.720),
        (27.600, 84.790),
        (27.380, 84.600),
        (27.330, 84.300),
    ],
    # D004: Lalitpur District (Patan, Jhamsikhel, Bungamati, Khokana, Godawari, Phulchoki, South Lalitpur)
    "d004": [
        (27.410, 85.240),
        (27.580, 85.275),
        (27.688, 85.298),
        (27.685, 85.348),
        (27.665, 85.372),
        (27.625, 85.430),
        (27.550, 85.445),
        (27.410, 85.420),
    ],
    # D005: Bhaktapur District (Bhaktapur, Thimi, Bode, Suryabinayak, Ranikot, Sanga, Changu Narayan, Nagarkot)
    "d005": [
        (27.615, 85.375),
        (27.682, 85.368),
        (27.715, 85.390),
        (27.735, 85.425),
        (27.735, 85.545),
        (27.675, 85.545),
        (27.625, 85.485),
        (27.610, 85.420),
    ],
    # D006: Mustang District (Ghasa, Lete, Kalopani, Marpha, Jomsom, Kagbeni, Muktinath, Upper Mustang, Lo Manthang, Kora La)
    "d006": [
        (28.560, 83.520),
        (28.750, 83.480),
        (29.050, 83.620),
        (29.350, 83.820),
        (29.350, 84.120),
        (29.000, 84.180),
        (28.750, 84.000),
        (28.560, 83.760),
    ],
    # D007: Ilam District (Ilam Bazaar, Mai Pokhari, Kanyam, Fikkal, Shree Antu, Pashupatinagar, Sandakpur, Deumai, Chulachuli)
    "d007": [
        (26.640, 87.650),
        (26.900, 87.620),
        (27.150, 87.850),
        (27.150, 88.060),
        (26.960, 88.180),
        (26.700, 88.160),
        (26.640, 87.900),
    ],
}


# Comprehensive Gazetteer of real-world destinations, municipalities, rural municipalities,
# trekking camps, base camps, villages, viewpoints, lakes, temples, and neighborhoods
# within SmartTrip's 7 trained districts.
DISTRICT_PLACES_GAZETTEER: list[dict[str, Any]] = [
    # =========================================================================
    # D001: KASKI DISTRICT
    # =========================================================================
    {
        "name": "Annapurna Base Camp",
        "district_id": "d001",
        "destination_id": "dest072",
        "latitude": 28.5300,
        "longitude": 83.8780,
        "category": "Trekking / Himalayan Base Camp",
        "description": "Iconic 4,130 m glacial amphitheater in northern Kaski surrounded by Annapurna I, Annapurna South, Hiunchuli, and Machhapuchhre.",
        "aliases": [
            "annapurna base camp",
            "abc",
            "abc trek",
            "annapurna base camp trek",
            "annapurna sanctuary",
            "annapurna south base camp",
            "annapurna conservation area",
            "annapurna rural municipality",
            "annapurna",
        ],
    },
    {
        "name": "Machhapuchhre Base Camp",
        "district_id": "d001",
        "destination_id": "dest073",
        "latitude": 28.5255,
        "longitude": 83.9080,
        "category": "Trekking / Alpine Base Camp",
        "description": "High-altitude base camp (3,700 m) at the foot of sacred Mt. Machhapuchhre (Fishtail) on the approach to Annapurna Sanctuary.",
        "aliases": [
            "machhapuchhre base camp",
            "mbc",
            "fishtail base camp",
            "machhapuchhare base camp",
            "machapuchare base camp",
            "machhapuchhre rural municipality",
            "machhapuchhre",
        ],
    },
    {
        "name": "Mardi Himal",
        "district_id": "d001",
        "destination_id": "dest074",
        "latitude": 28.4744,
        "longitude": 83.9272,
        "category": "Trekking / Ridge Viewpoint",
        "description": "Spectacular ridge trek in Kaski offering close-up views of Machhapuchhre, Annapurna South, and Hiunchuli from High Camp and Mardi Base Camp.",
        "aliases": [
            "mardi himal",
            "mardi himal base camp",
            "mardi himal trek",
            "mardi high camp",
            "mardi low camp",
            "forest camp mardi",
            "badal danda",
            "mardi",
            "rest camp mardi",
        ],
    },
    {
        "name": "Ghandruk",
        "district_id": "d001",
        "destination_id": "dest075",
        "latitude": 28.3769,
        "longitude": 83.8097,
        "category": "Heritage Gurung Village / Trekking Hub",
        "description": "Famous stone-slabbed Gurung heritage village in Kaski with panoramic views of Annapurna South, Hiunchuli, and Machhapuchhre, plus cultural museums and homestays.",
        "aliases": [
            "ghandruk",
            "ghandruk village",
            "old gurung museum ghandruk",
            "kimche",
            "birethanti",
            "nayapul",
            "lumle",
            "chandrakot",
            "salyan kaski",
            "poon hill gateway",
            "ghorepani ghandruk",
        ],
    },
    {
        "name": "Chhomrong & Jhinu Danda",
        "district_id": "d001",
        "destination_id": "dest076",
        "latitude": 28.4189,
        "longitude": 83.8211,
        "category": "Mountain Gateway & Natural Hot Springs",
        "description": "Last permanent Gurung settlement before the Annapurna Sanctuary, paired with Jhinu Danda's natural riverside hot springs along the Modi Khola.",
        "aliases": [
            "chhomrong",
            "chomrong",
            "jhinu danda",
            "jhinu hot spring",
            "jhinu",
            "sinuwa",
            "upper sinuwa",
            "lower sinuwa",
            "bamboo kaski",
            "bamboo abc",
            "dovan",
            "dobhan",
            "himalaya hotel",
            "hinku cave",
            "deurali",
            "deurali abc",
            "new bridge kaski",
            "kyumi",
            "samrung",
        ],
    },
    {
        "name": "Dhampus & Australian Camp",
        "district_id": "d001",
        "destination_id": "dest077",
        "latitude": 28.3106,
        "longitude": 83.8569,
        "category": "Hilltop Viewpoint / Short Trek",
        "description": "Picturesque Gurung ridge village and nearby meadow viewpoint (Thulo Kharka / Australian Camp) offering sweeping sunrise views of the Annapurna range.",
        "aliases": [
            "dhampus",
            "dhampus village",
            "australian camp",
            "australian base camp",
            "thulo kharka",
            "pothana",
            "pitam deurali",
            "kande",
        ],
    },
    {
        "name": "Sikles & Kapuche Lake",
        "district_id": "d001",
        "destination_id": "dest078",
        "latitude": 28.3586,
        "longitude": 84.1047,
        "category": "Gurung Village & Lowest Glacier Lake",
        "description": "One of Nepal's largest traditional Gurung villages in Madi Rural Municipality (Kaski) and the trailhead to Kapuche (2,546 m), the world's lowest-altitude glacier lake.",
        "aliases": [
            "sikles",
            "siklesh",
            "kapuche",
            "kapuche lake",
            "kapuche glacier lake",
            "huguchaur",
            "hugu goth",
            "madi rural municipality",
            "parche",
            "krapu danda",
        ],
    },
    {
        "name": "Khumai Danda & Korchan",
        "district_id": "d001",
        "destination_id": "dest079",
        "latitude": 28.3970,
        "longitude": 83.9350,
        "category": "Ridge Viewpoint / Great Machhapuchhre Trail",
        "description": "Spectacular 3,245 m ridge viewpoint directly beneath the southern face of Mt. Machhapuchhre on the Great Machhapuchhre Trail from Ghachowk and Hile Kharka.",
        "aliases": [
            "khumai danda",
            "khumai",
            "korchan",
            "korchan danda",
            "great machhapuchhre trail",
            "hile kharka",
            "mirsa",
            "sardikhola",
            "machhapuchhre model trek",
            "ribhan",
            "lachok",
        ],
    },
    {
        "name": "Kori Danda & Tangting",
        "district_id": "d001",
        "destination_id": "dest080",
        "latitude": 28.4200,
        "longitude": 84.1150,
        "category": "High Alpine Ridge & Gurung Village",
        "description": "High alpine pasture ridge (3,800 m) above Sikles and Tangting in northeast Kaski with close-up views of Annapurna II and Lamjung Himal.",
        "aliases": [
            "kori danda",
            "kori",
            "kori trek",
            "tangting",
            "tangting village",
            "yangjakot",
            "namarjung",
            "thumakodanda",
        ],
    },
    {
        "name": "Pumdikot & World Peace Pagoda Ridge",
        "district_id": "d001",
        "destination_id": "dest081",
        "latitude": 28.1872,
        "longitude": 83.9278,
        "category": "Hilltop Monument & Viewpoint",
        "description": "Southern ridge overlooking Phewa Lake and Pokhara Valley, crowned by the monumental 51-ft Shiva statue at Pumdikot and the World Peace Pagoda (Shanti Stupa).",
        "aliases": [
            "pumdikot",
            "pumdikot shiva statue",
            "world peace pagoda",
            "shanti stupa pokhara",
            "peace pagoda pokhara",
            "chhorepatan",
            "davis fall",
            "davids fall",
            "patale chhango",
            "gupteshwor",
            "gupteshwar mahadev cave",
        ],
    },
    {
        "name": "Lwang Ghalel & Astam Village",
        "district_id": "d001",
        "destination_id": "dest082",
        "latitude": 28.3380,
        "longitude": 83.8820,
        "category": "Tea Garden, Canyoning & Eco-Village",
        "description": "Organic high-hill tea gardens, Gurung community homestays, waterfalls for canyoning in Lwang Ghalel, and the peaceful eco-village ridge of Astam.",
        "aliases": [
            "lwang ghalel",
            "lwang",
            "ghalel",
            "astam",
            "astam village",
            "hyangjakot",
            "siding",
            "siding village",
        ],
    },
    {
        "name": "Landruk & Tadapani",
        "district_id": "d001",
        "destination_id": "dest083",
        "latitude": 28.3711,
        "longitude": 83.8289,
        "category": "Trekking Villages & Rhododendron Forest",
        "description": "Scenic trekking settlements across the Modi Khola valley and densely forested rhododendron ridges linking Ghandruk, Landruk, Tolka, and Tadapani.",
        "aliases": [
            "landruk",
            "tolka",
            "tadapani",
            "chuile",
            "isaru",
            "meshar danda",
        ],
    },
    {
        "name": "Pokhara",
        "district_id": "d001",
        "destination_id": "dest001",
        "latitude": 28.2096,
        "longitude": 83.9856,
        "category": "City / Travel Hub",
        "description": "Tourism capital of Nepal in Kaski District, famous for Phewa Lake, Himalayan views, caves, temples, and adventure sports.",
        "aliases": [
            "pokhara",
            "lakeside",
            "lakeside pokhara",
            "phewa lake",
            "fewa lake",
            "tal barahi",
            "baidam",
            "damside",
            "hallan chowk",
            "mahendrapul",
            "chipledhunga",
            "bindhyabasini",
            "mahendra cave",
            "bat cave",
            "chamere gupha",
            "seti gorge",
            "bagar",
            "batulechaur",
            "hemja",
            "pame",
            "methlang",
            "lovely hill",
            "kahun danda",
            "kahun",
            "matepani",
            "birauta",
            "prithvi chowk",
            "kalikasthan",
            "thulakot",
            "mattikhan",
            "kristi",
            "nirmal pokhari",
            "bharat pokhari",
            "armala",
            "chapakot",
        ],
    },
    {
        "name": "Begnas Lake",
        "district_id": "d001",
        "destination_id": "dest003",
        "latitude": 28.1739,
        "longitude": 84.0973,
        "category": "Lake / Nature",
        "description": "Tranquil freshwater lake in Lekhnath (Pokhara-31), Kaski known for boating, Majhikuna fish eateries, and Begnaskot views.",
        "aliases": [
            "begnas",
            "begnas lake",
            "begnas tal",
            "begnaskot",
            "majhikuna",
            "piple kaski",
            "sundaridanda",
            "lekhnath",
            "lakhnath",
            "talchowk",
            "seven lakes pokhara",
            "dipang lake",
            "khaste lake",
            "gunde lake",
            "niureni lake",
            "maidane lake",
        ],
    },
    {
        "name": "Rupa Lake",
        "district_id": "d001",
        "destination_id": "dest004",
        "latitude": 28.1538,
        "longitude": 84.1139,
        "category": "Lake / Nature",
        "description": "Scenic wetland lake in Rupa Rural Municipality, Kaski known for Rupakot viewpoints, birdwatching, and community fisheries.",
        "aliases": [
            "rupa",
            "rupa lake",
            "rupa tal",
            "rupakot",
            "rupa rural municipality",
            "hansapur kaski",
            "syaklung",
        ],
    },
    {
        "name": "Sarangkot",
        "district_id": "d001",
        "destination_id": "dest002",
        "latitude": 28.2417,
        "longitude": 83.9667,
        "category": "Hill / Viewpoint",
        "description": "Premier Himalayan sunrise viewpoint, paragliding launchpad, and zipline station above Pokhara and Phewa Lake.",
        "aliases": ["sarangkot", "sarangkot viewpoint", "sarangkot hill"],
    },
    {
        "name": "Kaskikot",
        "district_id": "d001",
        "destination_id": "dest005",
        "latitude": 28.2580,
        "longitude": 83.9044,
        "category": "Hill / Historic Ridge",
        "description": "Ancestral hilltop seat of the historic Kaski Kingdom and Shah dynasty along the ridge west of Sarangkot.",
        "aliases": ["kaskikot", "kaskikot durbar", "guptakali temple kaskikot"],
    },
    {
        "name": "Naudanda",
        "district_id": "d001",
        "destination_id": "dest006",
        "latitude": 28.3150,
        "longitude": 83.8510,
        "category": "Hill / Viewpoint",
        "description": "Scenic ridge settlement between Kaskikot and Kande offering wide panoramas of Pokhara Valley and the Annapurna range.",
        "aliases": ["naudanda", "naudanda kaski"],
    },
    {
        "name": "Ghalchowk",
        "district_id": "d001",
        "destination_id": "dest007",
        "latitude": 28.3300,
        "longitude": 83.9300,
        "category": "Village / Cultural",
        "description": "Traditional Gurung settlement north of Pokhara along the Seti River valley and gateway to Khumai Danda.",
        "aliases": ["ghalchowk", "ghachowk", "ghachok"],
    },
    {
        "name": "Sirubari",
        "district_id": "d001",
        "destination_id": "dest008",
        "latitude": 28.1315,
        "longitude": 83.7595,
        "category": "Village / Community Tourism",
        "description": "Nepal's pioneer model Gurung community homestay village on the southwestern border of the Kaski-Panchase hills.",
        "aliases": ["sirubari", "sirubari homestay", "thumro juro"],
    },
    {
        "name": "Panchase",
        "district_id": "d001",
        "destination_id": "dest009",
        "latitude": 28.2339,
        "longitude": 83.8522,
        "category": "Hill / Ecotourism / Hiking",
        "description": "Biodiverse 2,517 m forested peak and pilgrimage hill on the southwestern rim of Kaski overlooking Phewa Lake and eight Himalayan peaks.",
        "aliases": [
            "panchase",
            "panchase danda",
            "panchase bhanjyang",
            "bhadaure",
            "bhadaure tamagi",
            "harpankot",
        ],
    },

    # =========================================================================
    # D002: KATHMANDU DISTRICT
    # =========================================================================
    {
        "name": "Sundarijal & Chisapani",
        "district_id": "d002",
        "destination_id": "dest084",
        "latitude": 27.7725,
        "longitude": 85.4264,
        "category": "Nature / Waterfall & Hiking Gateway",
        "description": "Forested cascades, rock boulders, water reservoir, and the popular eastern trailhead into Shivapuri Nagarjun National Park toward Mulkharka and Chisapani.",
        "aliases": [
            "sundarijal",
            "sundarijal waterfall",
            "chisapani",
            "chisapani hike",
            "mulkharka",
            "gokarneshwor",
            "gokarna",
            "gokarna forest",
            "jagadol",
            "tarebhir",
        ],
    },
    {
        "name": "Sankhu & Bajrayogini",
        "district_id": "d002",
        "destination_id": "dest085",
        "latitude": 27.7314,
        "longitude": 85.4628,
        "category": "Heritage Newar Town & Pilgrimage Site",
        "description": "Ancient Newar trade town in northeastern Kathmandu (Shankharapur), famous for the sacred Salinadi river shrine and hilltop Bajrayogini temple.",
        "aliases": [
            "sankhu",
            "shankharapur",
            "bajrayogini",
            "vajrayogini sankhu",
            "salinadi",
            "sali nadi",
            "lapsiphedi",
            "jararsingh pauwa",
        ],
    },
    {
        "name": "Pharping & Champadevi Hill",
        "district_id": "d002",
        "destination_id": "dest086",
        "latitude": 27.6167,
        "longitude": 85.2833,
        "category": "Religious Caves, Monasteries & Rim Hike",
        "description": "Sacred southern Kathmandu valley hub featuring Guru Rinpoche's meditation caves (Asura & Yanglesho), Tibetan monasteries, Sheshnarayan, and the Champadevi ridge trail.",
        "aliases": [
            "pharping",
            "asura cave",
            "yanglesho",
            "sheshnarayan",
            "dollu",
            "champadevi",
            "champa devi",
            "hattiban",
            "chhaimale",
            "chalnakhel",
        ],
    },
    {
        "name": "Chobhar Gorge & Taudaha Lake",
        "district_id": "d002",
        "destination_id": "dest087",
        "latitude": 27.6517,
        "longitude": 85.2939,
        "category": "Geological Gorge & Natural Wetland Lake",
        "description": "Legendary limestone gorge cut by Manjushree to drain the ancient Kathmandu lake, paired with the nearby natural wetland lake of Taudaha.",
        "aliases": [
            "chobhar",
            "chovar",
            "chobhar gorge",
            "manjushree park",
            "adinath lokeshwor",
            "taudaha",
            "taudaha lake",
        ],
    },
    {
        "name": "Dahachok & White Gumba",
        "district_id": "d002",
        "destination_id": "dest088",
        "latitude": 27.7120,
        "longitude": 85.2350,
        "category": "Historic Ridge Viewpoint & Monastery",
        "description": "Western Kathmandu ridge spanning Kalu Pandey's historic burial fort at Dahachok, Indradaha, Switzerland Park, and the hilltop Druk Amitabha Mountain (White Gumba).",
        "aliases": [
            "dahachok",
            "kalu pandey danda",
            "kalupandey",
            "indradaha",
            "switzerland park",
            "white gumba",
            "seto gumba",
            "amitabha monastery",
            "ramkot",
            "sitapaila",
            "ichangu",
            "ichangu narayan",
            "thankot",
            "matatirtha",
            "nagarjun",
            "jamacho",
            "tarakeshwor",
            "jhor",
            "jhor waterfall",
        ],
    },
    {
        "name": "Kathmandu Durbar Square",
        "district_id": "d002",
        "destination_id": "dest010",
        "latitude": 27.7040,
        "longitude": 85.3070,
        "category": "Heritage/Religious",
        "description": "UNESCO World Heritage royal palace square in the historic heart of Kathmandu (Basantapur / Hanuman Dhoka).",
        "aliases": [
            "kathmandu durbar square",
            "basantapur",
            "hanuman dhoka",
            "kumari ghar",
            "kasthamandap",
            "new road kathmandu",
            "dharahara",
            "sundhara",
            "ratnapark",
            "rani pokhari",
            "kalimati",
            "tripureshwor",
            "maitighar",
            "baneshwor",
            "new baneshwor",
            "koteshwor",
            "tinkune",
            "putalisadak",
            "bagbazar",
        ],
    },
    {
        "name": "Thamel",
        "district_id": "d002",
        "destination_id": "dest014",
        "latitude": 27.7154,
        "longitude": 85.3123,
        "category": "Urban/Tourist Hub",
        "description": "Kathmandu's vibrant traveler neighborhood with heritage courtyards, cafes, gear shops, and cultural venues.",
        "aliases": [
            "thamel",
            "chhetrapati",
            "paknajol",
            "thahity",
            "jyatha",
            "lazimpat",
            "baluwatar",
            "maharajgunj",
            "naxal",
            "panipokhari",
            "bansbari",
            "samakhusi",
            "gongabu",
            "balaju",
            "baisdhara",
        ],
    },
    {
        "name": "Boudhanath Stupa",
        "district_id": "d002",
        "destination_id": "dest013",
        "latitude": 27.7215,
        "longitude": 85.3620,
        "category": "Religious/Heritage",
        "description": "UNESCO World Heritage Buddhist stupa and heart of Tibetan culture and monasteries in Kathmandu.",
        "aliases": [
            "boudha",
            "bouddha",
            "boudhanath",
            "baudhanath",
            "boudhanath stupa",
            "jorpati",
            "kapan",
            "kopan",
            "kopan monastery",
            "mulpani",
            "gothatar",
            "kageshwori",
        ],
    },
    {
        "name": "Swayambhunath Stupa",
        "district_id": "d002",
        "destination_id": "dest011",
        "latitude": 27.7149,
        "longitude": 85.2903,
        "category": "Religious/Heritage",
        "description": "Ancient hilltop Buddhist stupa (Monkey Temple) overlooking Kathmandu Valley.",
        "aliases": [
            "swayambhu",
            "swayambhunath",
            "swayambhunath stupa",
            "monkey temple",
            "chhauni",
            "bijeshwori",
            "kalanki",
            "tahachal",
        ],
    },
    {
        "name": "Pashupatinath Temple",
        "district_id": "d002",
        "destination_id": "dest012",
        "latitude": 27.7106,
        "longitude": 85.3486,
        "category": "Religious/Heritage",
        "description": "Sacred UNESCO World Heritage Hindu temple complex along the Bagmati River.",
        "aliases": [
            "pashupati",
            "pashupatinath",
            "pashupatinath temple",
            "guhyeshwari",
            "gaushala",
            "sinamangal",
            "battisputali",
        ],
    },
    {
        "name": "Budhanilkantha Temple",
        "district_id": "d002",
        "destination_id": "dest020",
        "latitude": 27.7833,
        "longitude": 85.3667,
        "category": "Religious",
        "description": "Sacred 7th-century open-air reclining Vishnu shrine at the northern foot of Shivapuri Hill, adjacent to historic Tokha.",
        "aliases": [
            "budhanilkantha",
            "sleeping vishnu",
            "jalakshayan narayan",
            "tokha",
            "chandeshwori tokha",
            "chapali",
        ],
    },
    {
        "name": "Shivapuri Nagarjun National Park",
        "district_id": "d002",
        "destination_id": "dest019",
        "latitude": 27.7833,
        "longitude": 85.3833,
        "category": "Nature/Trekking",
        "description": "Forested national park crowning the northern rim of Kathmandu Valley with Nagi Gompa, Bagdwar, and Shivapuri Peak.",
        "aliases": [
            "shivapuri",
            "shivapuri national park",
            "nagi gompa",
            "bagdwar",
            "bishnudwar",
            "pani muhan",
        ],
    },
    {
        "name": "Chandragiri Hills",
        "district_id": "d002",
        "destination_id": "dest018",
        "latitude": 27.6667,
        "longitude": 85.2167,
        "category": "Nature/Viewpoint",
        "description": "Southwestern hilltop cable-car resort and Bhaleshwor Mahadev shrine offering wide Himalayan panoramas.",
        "aliases": [
            "chandragiri",
            "chandragiri hills",
            "chandragiri cable car",
            "bhaleshwor mahadev",
        ],
    },
    {
        "name": "Kirtipur",
        "district_id": "d002",
        "destination_id": "dest017",
        "latitude": 27.6774,
        "longitude": 85.2769,
        "category": "Heritage Town",
        "description": "Historic hilltop Newar town known for Bagh Bhairab, Chilancho Stupa, Uma Maheshwor, and authentic Newari cuisine.",
        "aliases": ["kirtipur", "bagh bhairab", "chilancho", "tribhuvan university"],
    },
    {
        "name": "Dakshinkali Temple",
        "district_id": "d002",
        "destination_id": "dest022",
        "latitude": 27.5833,
        "longitude": 85.2833,
        "category": "Religious",
        "description": "Forested southern gorge shrine dedicated to Goddess Kali in Dakshinkali Municipality.",
        "aliases": ["dakshinkali", "dakshinkali temple"],
    },

    # =========================================================================
    # D003: CHITWAN DISTRICT
    # =========================================================================
    {
        "name": "Madi Valley & Someshwor",
        "district_id": "d003",
        "destination_id": "dest089",
        "latitude": 27.4600,
        "longitude": 84.3100,
        "category": "Eco-Tourism Valley & Cultural Heritage",
        "description": "Scenic southern valley of Chitwan surrounded by Chitwan National Park and the Someshwor hills, home to Baikuntha Tal, Someshwor Kalika Fort, and Tharu homestays.",
        "aliases": [
            "madi",
            "madi valley",
            "madi chitwan",
            "madi municipality",
            "basantapur madi",
            "baikuntha tal",
            "someshwor",
            "someshwor kalika",
            "ayodhyapuri",
            "pandavnagar",
            "valmiki ashram",
        ],
    },
    {
        "name": "Upardangadhi & Chepang Hill Trail",
        "district_id": "d003",
        "destination_id": "dest090",
        "latitude": 27.7760,
        "longitude": 84.5680,
        "category": "Historic Hill Fort & Cultural Trek",
        "description": "18th-century stone mountain fort built by Shatrubhanjan Shah above Shaktikhor in Chitwan's Mahabharat hills along the indigenous Chepang cultural trail.",
        "aliases": [
            "upardangadhi",
            "upardangadhi fort",
            "chisapani gadhi chitwan",
            "chepang hill",
            "chepang hill trail",
            "kalika municipality",
            "lothar",
            "korak",
            "siddhi chitwan",
            "bhandara",
            "rapti municipality",
            "khairahani",
            "kumrose",
        ],
    },
    {
        "name": "Jalbire Waterfall & Kurintar",
        "district_id": "d003",
        "destination_id": "dest091",
        "latitude": 27.8010,
        "longitude": 84.4690,
        "category": "Waterfall, Canyoning & River Hub",
        "description": "Northern Chitwan's adventure corridor featuring the 102 m Lamo Jharana (Jalbire Waterfall), Trishuli river rafting camps, Darechok, and Kurintar cable car base.",
        "aliases": [
            "jalbire",
            "jalbire waterfall",
            "lamo jharana",
            "kurintar",
            "darechok",
            "mugling",
            "ichhakamana",
            "chandi bhanjyang",
            "kaule chitwan",
            "fisling",
            "chumlingtar",
        ],
    },
    {
        "name": "Patihani & Jagatpur",
        "district_id": "d003",
        "destination_id": "dest092",
        "latitude": 27.5580,
        "longitude": 84.3350,
        "category": "Rapti Riverfront & Safari Gateway",
        "description": "Peaceful central-west safari zone of Chitwan along the Rapti River featuring Patihani Umbrella Street, luxury jungle lodges, and Kasara core-park access.",
        "aliases": [
            "patihani",
            "umbrella street patihani",
            "jagatpur",
            "chanauli",
            "geetanagar",
            "shivanagar chitwan",
            "mangalpur",
        ],
    },
    {
        "name": "Sauraha",
        "district_id": "d003",
        "destination_id": "dest025",
        "latitude": 27.5833,
        "longitude": 84.5167,
        "category": "Wildlife & Cultural Tourism Hub",
        "description": "Primary eastern safari gateway to Chitwan National Park along the Rapti River.",
        "aliases": [
            "sauraha",
            "chitwan national park",
            "ratnanagar",
            "tandi",
            "bachhauli",
            "baghmara",
            "jankauli",
            "khorsor",
            "elephant breeding centre",
        ],
    },
    {
        "name": "Bharatpur",
        "district_id": "d003",
        "destination_id": "dest031",
        "latitude": 27.6833,
        "longitude": 84.4333,
        "category": "District Headquarters City",
        "description": "Commercial and hospitality center of Chitwan District along the Narayani River, including twin market hub Narayangarh.",
        "aliases": [
            "bharatpur",
            "narayangarh",
            "narayangadh",
            "narayanghat",
            "pulchowk chitwan",
            "chaubis kothi",
            "ramnagar chitwan",
            "jugedi",
            "dasdhunga",
        ],
    },
    {
        "name": "Meghauli",
        "district_id": "d003",
        "destination_id": "dest029",
        "latitude": 27.5325,
        "longitude": 84.1866,
        "category": "Wildlife & Village Tourism",
        "description": "Western gateway to Chitwan National Park at the Golaghat confluence of the Rapti and Narayani rivers.",
        "aliases": ["meghauli", "golaghat", "golaghat confluence"],
    },
    {
        "name": "Amaltari-Barauli",
        "district_id": "d003",
        "destination_id": "dest030",
        "latitude": 27.6180,
        "longitude": 84.1500,
        "category": "Community Homestay Village",
        "description": "Tharu and Bote riverside community homestay area along the Narayani River.",
        "aliases": ["amaltari", "barauli", "amaltari-barauli"],
    },
    {
        "name": "Kasara (Chitwan National Park Headquarters)",
        "district_id": "d003",
        "destination_id": "dest026",
        "latitude": 27.5822,
        "longitude": 84.3667,
        "category": "National Park Headquarters",
        "description": "Core park headquarters housing the Gharial Conservation Breeding Centre and Bikram Baba shrine.",
        "aliases": ["kasara", "gharial breeding centre", "bikram baba"],
    },
    {
        "name": "Bishazari Tal (Beeshazar / Twenty Thousand Lakes)",
        "district_id": "d003",
        "destination_id": "dest027",
        "latitude": 27.6181,
        "longitude": 84.4364,
        "category": "Ramsar Wetland",
        "description": "UNESCO Ramsar oxbow lake system in the Barandabhar forest corridor of Chitwan.",
        "aliases": [
            "bishazari tal",
            "beeshazar",
            "beeshazar lake",
            "twenty thousand lakes",
            "barandabhar",
        ],
    },
    {
        "name": "Devghat Dham",
        "district_id": "d003",
        "destination_id": "dest028",
        "latitude": 27.6608,
        "longitude": 84.3844,
        "category": "Religious & Pilgrimage Site",
        "description": "Sacred confluence of the Kali Gandaki and Trishuli rivers just north of Bharatpur.",
        "aliases": ["devghat", "devghat dham"],
    },
    {
        "name": "Siraichuli Hill (Shaktikhor)",
        "district_id": "d003",
        "destination_id": "dest032",
        "latitude": 27.7300,
        "longitude": 84.6700,
        "category": "Hill Viewpoint",
        "description": "Highest peak in Chitwan District (1,945 m) above Shaktikhor offering sunrise views from Dhaulagiri to Langtang.",
        "aliases": ["siraichuli", "shaktikhor", "siraichuli hill"],
    },

    # =========================================================================
    # D004: LALITPUR DISTRICT
    # =========================================================================
    {
        "name": "Phulchoki Hill",
        "district_id": "d004",
        "destination_id": "dest093",
        "latitude": 27.5711,
        "longitude": 85.4056,
        "category": "Mountain Peak / Nature & Birdwatching",
        "description": "Highest peak surrounding Kathmandu Valley (2,782 m) in Lalitpur, renowned for rhododendron forests, 300+ bird species, winter snowfall, and Phulchoki Mai shrine.",
        "aliases": [
            "phulchoki",
            "phulchowki",
            "pulchowki",
            "phulchoki hill",
            "phulchoki hike",
        ],
    },
    {
        "name": "Lakuri Bhanjyang & Lamatar",
        "district_id": "d004",
        "destination_id": "dest094",
        "latitude": 27.6140,
        "longitude": 85.4150,
        "category": "Hill Station / Viewpoint & Hiking",
        "description": "Eastern Lalitpur ridge in Mahalaxmi Municipality offering panoramic sunrise views over Kathmandu Valley, paragliding, pine forest picnics, and hiking routes.",
        "aliases": [
            "lakuri bhanjyang",
            "lankuri bhanjyang",
            "lamatar",
            "mahalaxmi municipality",
            "siddhipur",
            "imadol",
            "tikathali",
            "changathali",
        ],
    },
    {
        "name": "Lele, Tika Bhairab & Bhattedanda",
        "district_id": "d004",
        "destination_id": "dest095",
        "latitude": 27.5670,
        "longitude": 85.3350,
        "category": "Rural Valley, Pilgrimage & Ridge Viewpoint",
        "description": "Southern Lalitpur gateway spanning the ancient shrines of Lele and Tika Bhairab, pine hills of Dalchoki, and the dramatic mountain viewpoint at Bhattedanda Radar Station.",
        "aliases": [
            "lele",
            "tika bhairab",
            "tikabhairab",
            "bhattedanda",
            "tinpane bhanjyang",
            "dalchoki",
            "konjyosom",
            "chaughare",
            "bhardeu",
            "nallu",
            "bagmati rural municipality lalitpur",
            "santaneshwor",
            "santaneswar",
            "thaiba",
            "badegaun",
            "dukuchhap",
            "champi",
        ],
    },
    {
        "name": "Gotikhel & Simba Falls",
        "district_id": "d004",
        "destination_id": "dest096",
        "latitude": 27.4950,
        "longitude": 85.3750,
        "category": "Waterfall, Pilgrimage & Eco-Trail",
        "description": "Lush southern hills of Mahankal Rural Municipality in Lalitpur featuring the multi-tiered Simba Waterfall (Manikhel), Vaitarni Dham, and Kaleshwor Mahadev.",
        "aliases": [
            "gotikhel",
            "simba falls",
            "simba waterfall",
            "simba jharana",
            "manikhel",
            "mahankal",
            "mahankal rural municipality",
            "vaitarni dham",
            "kaleshwor",
            "bukhel",
            "gimdi",
            "ashrang",
            "pyutar",
        ],
    },
    {
        "name": "Patan Old City (Patan Durbar Square Area)",
        "district_id": "d004",
        "destination_id": "dest034",
        "latitude": 27.6730,
        "longitude": 85.3250,
        "category": "Historic City / UNESCO Heritage Core",
        "description": "Ancient Newar royal city (Yala) centered on Patan Durbar Square, Golden Temple, Kumbheshwar, and historic Buddhist courtyards.",
        "aliases": [
            "patan",
            "yala",
            "patan durbar square",
            "patan old city",
            "mangal bazaar",
            "golden temple patan",
            "hiranya varna mahavihar",
            "kumbheshwar",
            "mahabouddha",
            "pimbahal",
            "pim bahal",
            "nagbahal",
            "gabahal",
            "chyasal",
            "lagankhel",
            "kumaripati",
            "balkumari lalitpur",
            "gwarko",
            "satdobato",
            "kupondole",
            "kupandole",
            "chakupat",
        ],
    },
    {
        "name": "Jawalakhel-Pulchowk",
        "district_id": "d004",
        "destination_id": "dest035",
        "latitude": 27.6730,
        "longitude": 85.3140,
        "category": "Urban Cultural & Leisure Area",
        "description": "Vibrant cultural and dining neighborhoods of Lalitpur including Central Zoo, Tibetan handicraft center, Jhamsikhel (Jhamel), and Sanepa.",
        "aliases": [
            "jawalakhel",
            "pulchowk",
            "jhamsikhel",
            "jhamel",
            "sanepa",
            "ekantakuna",
            "nakkhu",
            "bhaisepati",
            "sainbu",
            "dhapakhel",
        ],
    },
    {
        "name": "Godawari",
        "district_id": "d004",
        "destination_id": "dest038",
        "latitude": 27.6000,
        "longitude": 85.3700,
        "category": "Nature & Pilgrimage Hill Destination",
        "description": "Botanical garden, sacred springs, marble quarry foothills, and trout farms at the base of Phulchoki Hill in Lalitpur.",
        "aliases": [
            "godawari",
            "godavari",
            "national botanical garden",
            "godawari kunda",
            "naudhara",
            "bishankhu narayan",
        ],
    },
    {
        "name": "Bungamati",
        "district_id": "d004",
        "destination_id": "dest036",
        "latitude": 27.6200,
        "longitude": 85.3000,
        "category": "Traditional Newar Village",
        "description": "Historic woodcarving artisan village and winter home of Rato Machhindranath in Lalitpur.",
        "aliases": ["bungamati", "karyabinayak", "karya binayak", "chunikhel lalitpur"],
    },
    {
        "name": "Khokana",
        "district_id": "d004",
        "destination_id": "dest037",
        "latitude": 27.6390,
        "longitude": 85.3000,
        "category": "Traditional Newar Village",
        "description": "Living heritage Newar settlement in Lalitpur famed for traditional mustard-oil mills and Sikali Mai Jatra.",
        "aliases": ["khokana", "sikali", "sikali chaur", "rudrayani"],
    },
    {
        "name": "Chapagaun",
        "district_id": "d004",
        "destination_id": "dest039",
        "latitude": 27.6100,
        "longitude": 85.3200,
        "category": "Rural Newar Village & Pilgrimage Site",
        "description": "Historic southern Lalitpur town surrounded by the sacred woodland shrine of Bajra Barahi.",
        "aliases": ["chapagaun", "bajra barahi", "bajrabarahi", "vajravarahi"],
    },

    # =========================================================================
    # D005: BHAKTAPUR DISTRICT
    # =========================================================================
    {
        "name": "Ranikot, Ghyampedanda & Pilot Baba",
        "district_id": "d005",
        "destination_id": "dest097",
        "latitude": 27.6280,
        "longitude": 85.4320,
        "category": "Hilltop Viewpoint, Zipline & Spiritual Ridge",
        "description": "Forested southern ridge of Bhaktapur above Suryabinayak offering Pilot Baba Ashram, Ghyampedanda zipline & sky-cycling, Ranikot Gadhi, and Anantalingeshwor.",
        "aliases": [
            "ranikot",
            "ghyampedanda",
            "ghyampe danda",
            "pilot baba",
            "pilot baba ashram",
            "anantalingeshwor",
            "gundu",
            "dadhikot",
            "balkot",
            "sirutar",
            "katunje",
        ],
    },
    {
        "name": "Sanga (Kailashnath Mahadev)",
        "district_id": "d005",
        "destination_id": "dest098",
        "latitude": 27.6439,
        "longitude": 85.4744,
        "category": "Monumental Religious Landmark & Hilltop",
        "description": "Eastern gateway ridge of Bhaktapur crowned by the 143-ft Kailashnath Mahadev statue, one of the tallest Shiva statues in the world.",
        "aliases": [
            "sanga",
            "kailashnath",
            "kailashnath mahadev",
            "kailashnath mahadev statue",
            "jagati",
            "nalinchowk",
            "chitapol",
        ],
    },
    {
        "name": "Doleshwor Mahadev (Sipadole)",
        "district_id": "d005",
        "destination_id": "dest099",
        "latitude": 27.6380,
        "longitude": 85.4460,
        "category": "Sacred Pilgrimage Shrine",
        "description": "Revered Hindu pilgrimage complex in Suryabinayak (Sipadole), officially recognized as the head part of Kedarnath Jyotirlinga.",
        "aliases": [
            "doleshwor",
            "doleshwar",
            "doleshwor mahadev",
            "doleshwar mahadev",
            "sipadole",
            "nankhel",
        ],
    },
    {
        "name": "Bhaktapur Durbar Square",
        "district_id": "d005",
        "destination_id": "dest044",
        "latitude": 27.6720,
        "longitude": 85.4281,
        "category": "Heritage Site (UNESCO World Heritage)",
        "description": "Medieval Newar royal city (Khwopa / Bhadgaon) celebrated for the 55-Window Palace, Golden Gate, Nyatapola, Pottery Square, and Juju Dhau.",
        "aliases": [
            "bhaktapur durbar square",
            "bhadgaon",
            "khwopa",
            "siddha pokhari",
            "kamalbinayak",
            "sallaghari",
            "hanuman ghat bhaktapur",
        ],
    },
    {
        "name": "Nagarkot",
        "district_id": "d005",
        "destination_id": "dest049",
        "latitude": 27.7170,
        "longitude": 85.5200,
        "category": "Hill Station / Viewpoint",
        "description": "Famous Himalayan sunrise hill station on the northeastern rim of Bhaktapur with pine trails, Buddha Peace Park, and panoramic views from Dhaulagiri to Everest.",
        "aliases": [
            "nagarkot",
            "nagarkot view tower",
            "telkot",
            "muhanpokhari",
            "bojhini",
            "bojhini dam",
            "kharipati",
            "bageshwori",
            "buddha peace park nagarkot",
        ],
    },
    {
        "name": "Changu Narayan",
        "district_id": "d005",
        "destination_id": "dest048",
        "latitude": 27.7163,
        "longitude": 85.4279,
        "category": "Heritage Site (UNESCO World Heritage)",
        "description": "Nepal's oldest dated temple complex (4th-century Licchavi era) perched on a ridge north of Bhaktapur.",
        "aliases": [
            "changu narayan",
            "changunarayan",
            "changu",
            "duwakot",
            "jhaukhel",
            "chhaling",
            "tathali",
            "sudol",
        ],
    },
    {
        "name": "Madhyapur Thimi",
        "district_id": "d005",
        "destination_id": "dest051",
        "latitude": 27.6800,
        "longitude": 85.3870,
        "category": "Historic Newar Town",
        "description": "Ancient Newar craft town famous for ceramics, masks, Balkumari Temple, and the vibrant Sindoor Jatra festival.",
        "aliases": [
            "thimi",
            "madhyapur thimi",
            "balkumari thimi",
            "digu tole",
            "nigoo pukhu",
            "lokanthali",
            "kaushaltar",
            "gatthaghar",
            "tigani",
            "nagadesh",
        ],
    },

    # =========================================================================
    # D006: MUSTANG DISTRICT
    # =========================================================================
    {
        "name": "Dhumba Lake & Kuchab Terenga",
        "district_id": "d006",
        "destination_id": "dest100",
        "latitude": 28.7580,
        "longitude": 83.7110,
        "category": "Sacred Alpine Lake & Monastery",
        "description": "Sacred heart-shaped emerald alpine lake below Nilgiri Himal near Thini and Jomsom, paired with the hilltop Kuchab Terenga Nyingma monastery.",
        "aliases": [
            "dhumba lake",
            "dhumba",
            "dhumba tal",
            "kuchab terenga",
            "gharapjhong",
            "syang",
            "syang village",
            "chimang",
        ],
    },
    {
        "name": "Kalopani, Lete & Titi Lake",
        "district_id": "d006",
        "destination_id": "dest101",
        "latitude": 28.6410,
        "longitude": 83.6010,
        "category": "Deepest Gorge, Pine Forest & Alpine Lake",
        "description": "Southern Mustang gateway in Thasang where the Kali Gandaki carves between 8,000 m Dhaulagiri and Annapurna I, featuring Titi Lake, Larjung, and Dhaulagiri Icefall views.",
        "aliases": [
            "kalopani",
            "lete",
            "titi lake",
            "thasang",
            "larjung",
            "kobang",
            "naurikot",
            "sauru",
            "ghasa",
            "kali gandaki gorge",
            "dhaulagiri icefall",
        ],
    },
    {
        "name": "Lupra (Lubra) Bon Village",
        "district_id": "d006",
        "destination_id": "dest102",
        "latitude": 28.8050,
        "longitude": 83.7920,
        "category": "Ancient Pre-Buddhist Bon Heritage Village",
        "description": "Hidden settlement in the Panda Khola canyon between Jomsom and Muktinath that preserves Mustang's ancient pre-Buddhist Bon religion and Yungdrung Phuntsok Ling Gompa.",
        "aliases": [
            "lupra",
            "lubra",
            "lupra village",
            "lubra village",
            "bon monastery mustang",
            "panda khola",
        ],
    },
    {
        "name": "Chhoser Sky Caves & Kora La Border",
        "district_id": "d006",
        "destination_id": "dest103",
        "latitude": 29.2280,
        "longitude": 83.9720,
        "category": "Ancient Sky Caves & Trans-Himalayan Plateau",
        "description": "Five-storey prehistoric cliff-carved Shija Jhong sky caves, rock-built Garphu and Nyiphuk monasteries in Chhoser, and the high 4,660 m Kora La pass on the Upper Mustang plateau.",
        "aliases": [
            "chhoser",
            "chhoser caves",
            "shija jhong",
            "jhong cave",
            "sky caves mustang",
            "garphu",
            "nyiphuk",
            "kora la",
            "korala",
            "korala border",
            "namgyal gompa",
            "tingkhar",
            "chhonup",
        ],
    },
    {
        "name": "Jomsom",
        "district_id": "d006",
        "destination_id": "dest053",
        "latitude": 28.7806,
        "longitude": 83.7225,
        "category": "Town / District headquarters",
        "description": "Administrative headquarters and airport hub of Mustang District on the Kali Gandaki River beneath Nilgiri Peak.",
        "aliases": ["jomsom", "lower mustang", "mustang eco museum"],
    },
    {
        "name": "Marpha",
        "district_id": "d006",
        "destination_id": "dest054",
        "latitude": 28.7537,
        "longitude": 83.6861,
        "category": "Village (Thakali)",
        "description": "Whitewashed flagstone Thakali heritage village renowned as Nepal's apple capital.",
        "aliases": ["marpha", "chhairo", "chhairo gompa"],
    },
    {
        "name": "Kagbeni",
        "district_id": "d006",
        "destination_id": "dest057",
        "latitude": 28.8372,
        "longitude": 83.7838,
        "category": "Medieval village / gateway",
        "description": "500-year-old mud-brick fortress village at the confluence of the Kali Gandaki and Jhong rivers, gateway to Upper Mustang.",
        "aliases": [
            "kagbeni",
            "tiri village",
            "chhusang",
            "chusang",
            "tangbe",
            "tetang",
            "chele",
            "samar",
            "gyakar",
            "varagung muktichhetra",
        ],
    },
    {
        "name": "Muktinath",
        "district_id": "d006",
        "destination_id": "dest059",
        "latitude": 28.8174,
        "longitude": 83.8702,
        "category": "Pilgrimage site (Hindu & Buddhist)",
        "description": "Sacred 3,800 m pilgrimage complex of Mukti Narayan, 108 Muktidhara water spouts, and the Jwala Mai eternal flame below Thorong La.",
        "aliases": [
            "muktinath",
            "muktinath temple",
            "mukti kshetra",
            "ranipauwa",
            "khinga",
            "purang",
            "chongur",
            "thorong la",
            "thorung la",
            "thorong phedi",
        ],
    },
    {
        "name": "Lo Manthang",
        "district_id": "d006",
        "destination_id": "dest062",
        "latitude": 29.1829,
        "longitude": 83.9569,
        "category": "Walled medieval city",
        "description": "15th-century walled capital of the former Kingdom of Lo in Upper Mustang, famous for its royal palace, Thubchen & Jampa monasteries, and Tiji Festival.",
        "aliases": [
            "lo manthang",
            "lomanthang",
            "upper mustang",
            "kingdom of lo",
            "yara",
            "luri gompa",
            "damodar kunda",
            "lo ghekar",
            "ghar gompa",
            "dhakmar",
            "drakmar",
            "syangboche",
            "ghiling",
            "chungsi cave",
        ],
    },

    # =========================================================================
    # D007: ILAM DISTRICT
    # =========================================================================
    {
        "name": "Pashupatinagar & Karfok",
        "district_id": "d007",
        "destination_id": "dest104",
        "latitude": 26.9350,
        "longitude": 88.1250,
        "category": "Border Market, Tea Hills & Pine Ridge",
        "description": "Eastern Ilam border town neighboring Darjeeling, famous for shopping, Himalayan yak/cow cheese factories, Karfok pine forests, and Panchakanya (Sano Pathibhara).",
        "aliases": [
            "pashupatinagar",
            "karfok",
            "panchakanya ilam",
            "sano pathibhara",
            "suryodaya",
            "suryodaya municipality",
            "gorkhey",
            "hiley ilam",
            "samalbung",
            "harkate",
            "kolbung",
            "kutidanda",
            "salakpur",
            "jirmale",
            "rong rural municipality",
        ],
    },
    {
        "name": "Panitar Tea Garden & Todke Waterfall",
        "district_id": "d007",
        "destination_id": "dest105",
        "latitude": 26.9300,
        "longitude": 87.8100,
        "category": "Rolling Tea Estates & High Cascade",
        "description": "Picturesque terraced tea hills of Panitar in Deumai and the 280-ft two-tiered Todke Waterfall (Todke Jharana) near Mabu in northern Ilam.",
        "aliases": [
            "panitar",
            "panitar tea garden",
            "mangalbare",
            "todke waterfall",
            "todke jharana",
            "todke",
            "mabu",
            "jitpur ilam",
            "fakfokthum",
            "mangsebung",
            "larumba",
            "chulachuli",
            "danabari",
            "mai municipality",
            "maijogmai",
            "namsaling",
            "nayabazar ilam",
        ],
    },
    {
        "name": "Ilam Bazaar",
        "district_id": "d007",
        "destination_id": "dest063",
        "latitude": 26.9083,
        "longitude": 87.9264,
        "category": "Town / District HQ",
        "description": "Historic hill headquarters of Ilam District surrounded by Nepal's oldest tea garden (est. 1863), view tower, and Bhaludhunga forest.",
        "aliases": [
            "ilam",
            "illam",
            "elam",
            "ilam bazaar",
            "illam bazaar",
            "ilam bazar",
            "ilam tea garden",
            "chiyabari",
            "barbote",
            "sakhejung",
            "maibeni",
            "mai beni",
            "puwakhola",
            "godak",
            "kolbung",
            "eraotar",
            "shantidanda ilam",
        ],
    },
    {
        "name": "Bhaludhunga",
        "district_id": "d007",
        "destination_id": "dest105",
        "latitude": 26.9242,
        "longitude": 87.9185,
        "category": "Ecotourism Hill / Forest Viewpoint",
        "description": "Scenic pine-forested ridge and community ecotourism trail above Ilam Bazaar and Panitar in Ilam District, famous for sunrise viewpoints, cave rock formations, and tea-hill hikes.",
        "aliases": [
            "bhaludhunga",
            "baldhunga",
            "bhalu dhunga",
            "bal dhunga",
            "bhaludunga",
            "baldunga",
            "bhaludhunga ilam",
            "baldhunga ilam",
            "baldhunga illam",
            "bhaludhunga ecotourism pine park",
            "bhaludhunga pine park",
        ],
    },
    {
        "name": "Kanyam",
        "district_id": "d007",
        "destination_id": "dest065",
        "latitude": 26.8686,
        "longitude": 88.0672,
        "category": "Tea estate town",
        "description": "Iconic emerald tea garden slopes of Suryodaya Municipality in Ilam, popular for horse riding, traditional costume photography, and picnics.",
        "aliases": ["kanyam", "kanyam tea garden", "kanyam tea estate"],
    },
    {
        "name": "Shree Antu Danda",
        "district_id": "d007",
        "destination_id": "dest067",
        "latitude": 26.9158,
        "longitude": 88.1172,
        "category": "Viewpoint / Homestay village",
        "description": "Celebrated sunrise hill station (2,328 m) in eastern Ilam with Antu Pokhari boating lake, tea slopes, Kanchenjunga panoramas, and Lepcha community homestays.",
        "aliases": ["shree antu", "antu danda", "shree antu danda", "antu pokhari"],
    },
    {
        "name": "Sandakpur",
        "district_id": "d007",
        "destination_id": "dest068",
        "latitude": 27.1058,
        "longitude": 88.0017,
        "category": "Trekking destination / Border peak",
        "description": "Highest peak in Ilam District (3,636 m) offering a 180-degree panorama of four of the world's five highest peaks (Everest, Kanchenjunga, Lhotse, Makalu) and red panda habitat.",
        "aliases": [
            "sandakpur",
            "sandakphu",
            "sandakpur rural municipality",
            "jaubari",
            "tumling",
            "meghma",
            "kalpokhari",
            "jamuna ilam",
        ],
    },
    {
        "name": "Mai Pokhari",
        "district_id": "d007",
        "destination_id": "dest064",
        "latitude": 27.0069,
        "longitude": 87.9300,
        "category": "Wetland / Pilgrimage site",
        "description": "Sacred nine-cornered Ramsar mid-hill wetland lake surrounded by mossy cryptomeria and rhododendron forest north of Ilam Bazaar.",
        "aliases": ["mai pokhari", "maipokhari"],
    },
]


# Known places outside SmartTrip's 7 trained districts so we never waste network calls on them
OUT_OF_SCOPE_PLACES: set[str] = {
    "paris", "london", "tokyo", "new york", "dubai", "bangkok", "singapore",
    "delhi", "mumbai", "goa", "varanasi", "darjeeling", "sikkim", "lhasa",
    "beijing", "sydney", "rome", "berlin", "madrid", "toronto", "cairo",
    # Non-trained Nepal districts/places
    "lumbini", "bhairahawa", "butwal", "rupandehi", "janakpur", "dhanusha",
    "biratnagar", "morang", "dharan", "itahari", "sunsari", "birgunj", "parsa",
    "hetauda", "makwanpur", "chitlang", "kulekhani", "daman", "palpa", "tansen",
    "gorkha", "manakamana", "bandipur", "damauli", "tanahun", "besisahar",
    "lamjung", "ghale gaun", "manang", "tilicho", "tilicho lake", "myagdi",
    "beni", "ghorepani", "poon hill", "baglung", "dhorpatan", "kushma", "parbat",
    "syangja", "waling", "rara", "rara lake", "mugu", "jumla", "dolpa",
    "shey phoksundo", "phoksundo", "humla", "simikot", "bardiya", "nepalgunj",
    "banke", "surkhet", "birendranagar", "dang", "ghorahi", "tulsipur",
    "swargadwari", "pyuthan", "rolpa", "rukum", "dhangadhi", "kailali",
    "mahendranagar", "kanchanpur", "khaptad", "dadeldhura", "doti",
    "solukhumbu", "lukla", "namche", "namche bazaar", "everest base camp",
    "ebc", "gokyo", "khumbu", "taplejung", "pathibhara", "kanchenjunga base camp",
    "dhankuta", "hathikharka", "bhedetar", "terhathum", "basantapur terhathum",
    "sankhuwasabha", "makalu", "bhojpur", "khotang", "halesi", "okhaldhunga",
    "sindhuli", "ramechhap", "dolakha", "kalinchowk", "charikot", "jiri",
    "sindhupalchowk", "helambu", "panch pokhari", "kodari", "tatopani sindhupalchowk",
    "rasuwa", "langtang", "gosaikunda", "nuwakot", "bidur", "kakani", "trishuli",
    "dhading", "ruby valley", "kavre", "kavrepalanchok", "dhulikhel", "namobuddha",
    "panauti", "banepa", "bethanchowk", "palanchowk", "birtamod", "kakadbhitta",
    "damak", "jhapa", "bhadrapur",
}


def normalize_place_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    for suffix in (" nepal", " district", " municipality", " rural municipality", " metropolitan city"):
        if text.endswith(suffix) and len(text) > len(suffix) + 2:
            text = text[: -len(suffix)].strip()
    return text


def nepali_phonetic_key(value: Any) -> str:
    """
    Canonical phonetic key for Nepali-to-English romanized place names.
    Handles common transliteration differences such as:
    - Aspirated vs unaspirated consonants: bh/b, dh/d, th/t, ph/f/p, gh/g, kh/k, chh/ch, sh/s
    - Double consonants: illam -> ilam, fikkal -> fikal, chhomrong -> chomrong
    - Vowel variants: aa/a, ee/i, oo/u, ow/o, ou/o, au/o, ai/e, w/v
    - Compound word spacing: 'bhalu dhunga' == 'bhaludhunga' == 'baldhunga'
    """
    norm = normalize_place_text(value)
    if not norm:
        return ""
    s = re.sub(r"[\s\-]+", "", norm)
    for src, dst in (
        ("chh", "ch"),
        ("sh", "s"),
        ("bh", "b"),
        ("dh", "d"),
        ("th", "t"),
        ("ph", "f"),
        ("gh", "g"),
        ("kh", "k"),
        ("rh", "r"),
        ("wh", "w"),
        ("w", "v"),
        ("ow", "o"),
        ("ou", "o"),
        ("au", "o"),
        ("aa", "a"),
        ("ee", "i"),
        ("oo", "u"),
        ("ai", "e"),
        ("ei", "e"),
    ):
        s = s.replace(src, dst)
    # Collapse repeated characters (e.g. 'illam' -> 'ilam', 'fikkal' -> 'fikal')
    s = re.sub(r"(.)\1+", r"\1", s)
    return s


_OUT_OF_SCOPE_PHONETIC: set[str] = {
    nepali_phonetic_key(p) for p in OUT_OF_SCOPE_PLACES if nepali_phonetic_key(p)
}


def haversine_km(lat1: Any, lon1: Any, lat2: Any, lon2: Any) -> Optional[float]:
    try:
        la1, lo1, la2, lo2 = float(lat1), float(lon1), float(lat2), float(lon2)
        if not all(math.isfinite(v) for v in (la1, lo1, la2, lo2)):
            return None
    except (TypeError, ValueError):
        return None
    r = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2 - la1), math.radians(lo2 - lo1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(max(0.0, min(1.0, a))), math.sqrt(max(0.0, 1.0 - min(1.0, a))))


def is_within_nepal_bounds(latitude: Any, longitude: Any) -> bool:
    try:
        lat, lon = float(latitude), float(longitude)
        if not (math.isfinite(lat) and math.isfinite(lon)):
            return False
        return NEPAL_MIN_LAT <= lat <= NEPAL_MAX_LAT and NEPAL_MIN_LON <= lon <= NEPAL_MAX_LON
    except (TypeError, ValueError):
        return False


def point_in_polygon(lat: float, lon: float, polygon: list[tuple[float, float]]) -> bool:
    """Ray-casting point-in-polygon check for (latitude, longitude)."""
    inside = False
    n = len(polygon)
    if n < 3:
        return False
    p1_lat, p1_lon = polygon[0]
    for i in range(1, n + 1):
        p2_lat, p2_lon = polygon[i % n]
        if min(p1_lon, p2_lon) < lon <= max(p1_lon, p2_lon):
            if lat <= max(p1_lat, p2_lat):
                if p1_lon != p2_lon:
                    lat_intersect = (lon - p1_lon) * (p2_lat - p1_lat) / (p2_lon - p1_lon) + p1_lat
                else:
                    lat_intersect = p1_lat
                if p1_lat == p2_lat or lat <= lat_intersect:
                    inside = not inside
        p1_lat, p1_lon = p2_lat, p2_lon
    return inside


def _point_to_segment_distance_km(
    lat: float,
    lon: float,
    a_lat: float,
    a_lon: float,
    b_lat: float,
    b_lon: float,
) -> float:
    dx = b_lon - a_lon
    dy = b_lat - a_lat
    if dx == 0 and dy == 0:
        return haversine_km(lat, lon, a_lat, a_lon) or float("inf")
    t = ((lon - a_lon) * dx + (lat - a_lat) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    proj_lat = a_lat + t * dy
    proj_lon = a_lon + t * dx
    return haversine_km(lat, lon, proj_lat, proj_lon) or float("inf")


def distance_to_polygon_km(lat: float, lon: float, polygon: list[tuple[float, float]]) -> float:
    """Return 0.0 if inside polygon, otherwise minimum distance in km to any polygon edge."""
    if point_in_polygon(lat, lon, polygon):
        return 0.0
    min_dist = float("inf")
    n = len(polygon)
    for i in range(n):
        a_lat, a_lon = polygon[i]
        b_lat, b_lon = polygon[(i + 1) % n]
        dist = _point_to_segment_distance_km(lat, lon, a_lat, a_lon, b_lat, b_lon)
        if dist < min_dist:
            min_dist = dist
    return min_dist


def resolve_district_by_coordinates(
    latitude: Any,
    longitude: Any,
    destinations_df: Any = None,
    buffer_km: float = 5.0,
) -> Optional[dict[str, Any]]:
    """
    Determine which of the 7 trained districts contains (latitude, longitude).
    Uses polygon containment + nearest cataloged destination/gazetteer anchor
    to disambiguate adjacent district borders (e.g., Kathmandu Valley or Kaski/Mustang).
    """
    if not is_within_nepal_bounds(latitude, longitude):
        return None
    lat, lon = float(latitude), float(longitude)

    containing_districts: list[str] = []
    near_districts: list[tuple[float, str]] = []
    for district_id, polygon in DISTRICT_POLYGONS.items():
        if point_in_polygon(lat, lon, polygon):
            containing_districts.append(district_id)
        else:
            edge_dist = distance_to_polygon_km(lat, lon, polygon)
            if edge_dist <= buffer_km:
                near_districts.append((edge_dist, district_id))

    candidate_districts = list(containing_districts)
    if not candidate_districts and near_districts:
        near_districts.sort(key=lambda item: item[0])
        candidate_districts = [item[1] for item in near_districts]

    if not candidate_districts:
        return None

    # Find the nearest known destination or gazetteer point within the candidate districts
    best_district_id = candidate_districts[0]
    best_anchor_name = TRAINED_DISTRICT_META[best_district_id]["hub_name"]
    best_dest_id = TRAINED_DISTRICT_META[best_district_id]["default_destination_id"]
    best_dist = float("inf")

    for entry in DISTRICT_PLACES_GAZETTEER:
        d_id = entry["district_id"]
        if d_id not in candidate_districts and len(candidate_districts) > 0:
            # Allow gazetteer anchor within 6km across adjacent Kathmandu Valley borders
            if d_id not in {"d002", "d004", "d005"} or not any(
                c in {"d002", "d004", "d005"} for c in candidate_districts
            ):
                continue
        dist = haversine_km(lat, lon, entry["latitude"], entry["longitude"])
        if dist is not None and dist < best_dist:
            best_dist = dist
            best_district_id = d_id
            best_anchor_name = entry["name"]
            best_dest_id = entry["destination_id"]

    if destinations_df is not None and not getattr(destinations_df, "empty", True):
        for _, row in destinations_df.iterrows():
            d_id = str(row.get("district_id") or "").strip().lower()
            if d_id not in TRAINED_DISTRICT_META:
                continue
            if d_id not in candidate_districts and d_id not in {"d002", "d004", "d005"}:
                continue
            dist = haversine_km(lat, lon, row.get("latitude"), row.get("longitude"))
            if dist is not None and dist < best_dist:
                best_dist = dist
                best_district_id = d_id
                best_anchor_name = str(row.get("destination_name") or best_anchor_name)
                best_dest_id = str(row.get("destination_id") or best_dest_id).strip().lower()

    meta = TRAINED_DISTRICT_META[best_district_id]
    return {
        "district_id": best_district_id,
        "district_name": meta["district_name"],
        "nearest_destination_id": best_dest_id,
        "nearest_destination_name": best_anchor_name,
        "distance_to_anchor_km": round(best_dist, 2) if math.isfinite(best_dist) else 0.0,
        "latitude": lat,
        "longitude": lon,
    }


def match_gazetteer_place(query: str) -> Optional[dict[str, Any]]:
    """Match a user destination string against the 7-district place gazetteer (exact, phonetic, contained, and fuzzy)."""
    from difflib import SequenceMatcher

    cleaned = normalize_place_text(query)
    if not cleaned or cleaned in OUT_OF_SCOPE_PLACES:
        return None
    query_phonetic = nepali_phonetic_key(cleaned)
    if query_phonetic in _OUT_OF_SCOPE_PHONETIC:
        return None

    # 1. Exact alias match
    for entry in DISTRICT_PLACES_GAZETTEER:
        if cleaned == normalize_place_text(entry["name"]):
            return entry
        for alias in entry.get("aliases", []):
            if cleaned == normalize_place_text(alias):
                return entry

    # 2. Exact Nepali phonetic match (e.g. 'illam' -> 'ilam', 'fulchowki' -> 'phulchoki', 'bhalu dhunga' -> 'bhaludhunga')
    if len(query_phonetic) >= 3:
        for entry in DISTRICT_PLACES_GAZETTEER:
            if query_phonetic == nepali_phonetic_key(entry["name"]):
                return entry
            for alias in entry.get("aliases", []):
                if query_phonetic == nepali_phonetic_key(alias):
                    return entry

    # 3. Contained alias match (longest alias match wins, min 3 chars)
    best_entry = None
    best_len = 0
    padded_query = f" {cleaned} "
    for entry in DISTRICT_PLACES_GAZETTEER:
        candidates = [entry["name"]] + list(entry.get("aliases", []))
        for candidate in candidates:
            norm_cand = normalize_place_text(candidate)
            if len(norm_cand) < 3:
                continue
            if f" {norm_cand} " in padded_query or (len(norm_cand) >= 5 and norm_cand in cleaned):
                if len(norm_cand) > best_len:
                    best_len = len(norm_cand)
                    best_entry = entry
            elif len(cleaned) >= 4 and cleaned in norm_cand:
                if len(cleaned) > best_len:
                    best_len = len(cleaned)
                    best_entry = entry

    if best_entry is not None:
        return best_entry

    # 4. Fuzzy Nepali phonetic match (handles vowel omissions like 'baldhunga' vs 'bhaludhunga')
    stop_words = {"in", "at", "near", "around", "to", "from", "the", "of", "and", "trek", "trip", "tour", "visit"}
    query_tokens = [
        t for t in cleaned.split()
        if len(t) >= 4 and t not in stop_words
    ]
    if any(t in OUT_OF_SCOPE_PLACES or nepali_phonetic_key(t) in _OUT_OF_SCOPE_PHONETIC for t in query_tokens):
        return None

    fuzzy_targets = [query_phonetic] if len(query_phonetic) >= 5 else []
    for tok in query_tokens:
        pk = nepali_phonetic_key(tok)
        if len(pk) >= 5 and pk not in fuzzy_targets:
            fuzzy_targets.append(pk)

    if fuzzy_targets:
        best_fuzzy_entry = None
        best_ratio = 0.0
        for entry in DISTRICT_PLACES_GAZETTEER:
            candidates = [entry["name"]] + list(entry.get("aliases", []))
            for candidate in candidates:
                cand_pk = nepali_phonetic_key(candidate)
                if len(cand_pk) < 5:
                    continue
                for target_pk in fuzzy_targets:
                    if target_pk[0] != cand_pk[0]:
                        continue
                    if abs(len(target_pk) - len(cand_pk)) > 3:
                        continue
                    ratio = SequenceMatcher(None, target_pk, cand_pk).ratio()
                    if ratio >= 0.82 and ratio > best_ratio:
                        best_ratio = ratio
                        best_fuzzy_entry = entry
        if best_fuzzy_entry is not None:
            return best_fuzzy_entry

    return None


def _photon_feature_matches_query(query_cleaned: str, props: dict[str, Any]) -> bool:
    """
    Verify that a Photon geocoding result genuinely matches the queried place name
    and is NOT a generic 'Nepal' country centroid or unrelated Kathmandu fallback.
    """
    from difflib import SequenceMatcher

    osm_value = str(props.get("osm_value") or props.get("type") or "").strip().lower()
    if osm_value in {"country", "state", "region", "continent"}:
        return False

    country_code = str(props.get("countrycode") or "NP").strip().upper()
    if country_code and country_code != "NP":
        return False

    feat_name = normalize_place_text(props.get("name") or props.get("locality") or "")
    if not feat_name or feat_name in {"nepal"}:
        return False

    # Never allow a generic 'kathmandu' match unless the user actually asked for kathmandu/ktm
    if feat_name == "kathmandu" and "kathmandu" not in query_cleaned and "ktm" not in query_cleaned:
        return False

    if feat_name in query_cleaned or query_cleaned in feat_name:
        return True

    feat_pk = nepali_phonetic_key(feat_name)
    query_pk = nepali_phonetic_key(query_cleaned)
    if feat_pk and query_pk:
        if feat_pk in query_pk or query_pk in feat_pk:
            return True
        if SequenceMatcher(None, query_pk, feat_pk).ratio() >= 0.74:
            return True

    stop_words = {"in", "at", "near", "around", "to", "from", "the", "of", "and", "nepal"}
    for tok in query_cleaned.split():
        if len(tok) < 3 or tok in stop_words:
            continue
        tok_pk = nepali_phonetic_key(tok)
        for feat_tok in feat_name.split():
            if len(feat_tok) < 3:
                continue
            ft_pk = nepali_phonetic_key(feat_tok)
            if tok_pk == ft_pk or (len(tok_pk) >= 4 and SequenceMatcher(None, tok_pk, ft_pk).ratio() >= 0.76):
                return True
    return False


def _geocode_nepal_place(query: str) -> Optional[dict[str, Any]]:
    """
    Lightweight fallback geocoder using OSM Photon bounded strictly to Nepal.
    Never appends ', Nepal' to the query string (which would cause Photon to fall
    back to the 'Nepal' country point inside Kathmandu) and strictly verifies that
    the returned feature name matches the user's query.
    """
    cleaned = normalize_place_text(query)
    if not cleaned or cleaned in OUT_OF_SCOPE_PLACES:
        return None
    if nepali_phonetic_key(cleaned) in _OUT_OF_SCOPE_PHONETIC:
        return None
    for token in cleaned.split():
        if (token in OUT_OF_SCOPE_PLACES or nepali_phonetic_key(token) in _OUT_OF_SCOPE_PHONETIC) and len(cleaned.split()) <= 2:
            return None

    # Build candidate search queries without ', Nepal' so Photon never falls back to Nepal centroid
    search_variants = [cleaned]
    # Add common Nepali aspirated consonant restoration variant if initial consonant is unaspirated
    for prefix, aspirated in (("b", "bh"), ("d", "dh"), ("g", "gh"), ("k", "kh"), ("p", "ph"), ("c", "chh")):
        if cleaned.startswith(prefix) and not cleaned.startswith(aspirated):
            variant = aspirated + cleaned[len(prefix):]
            if variant not in search_variants:
                search_variants.append(variant)

    for search_q in search_variants[:3]:
        try:
            params = urlencode({
                "q": search_q,
                "limit": 5,
                "bbox": f"{NEPAL_MIN_LON},{NEPAL_MIN_LAT},{NEPAL_MAX_LON},{NEPAL_MAX_LAT}",
            })
            req = Request(
                f"https://photon.komoot.io/api/?{params}",
                headers={"User-Agent": "SmartTripAI/1.0"},
            )
            with urlopen(req, timeout=2.5) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            features = payload.get("features") or []
            for feat in features:
                coords = (feat.get("geometry") or {}).get("coordinates") or []
                if len(coords) < 2:
                    continue
                lon, lat = float(coords[0]), float(coords[1])
                if not is_within_nepal_bounds(lat, lon):
                    continue
                props = feat.get("properties") or {}
                if not _photon_feature_matches_query(cleaned, props):
                    continue
                prop_text = " ".join(
                    str(props.get(k) or "")
                    for k in ("name", "city", "county", "district", "state", "locality")
                ).lower()
                # Check if coordinates lie inside one of our 7 district polygons
                boundary_match = resolve_district_by_coordinates(lat, lon)
                if boundary_match:
                    return {
                        "latitude": lat,
                        "longitude": lon,
                        "district_id": boundary_match["district_id"],
                        "name": str(props.get("name") or query).strip(),
                    }
                # Or if Photon explicitly names one of the 7 trained districts as county/district
                for d_id, meta in TRAINED_DISTRICT_META.items():
                    d_name = meta["district_name"].lower()
                    if re.search(rf"\b{re.escape(d_name)}\b", prop_text):
                        return {
                            "latitude": lat,
                            "longitude": lon,
                            "district_id": d_id,
                            "name": str(props.get("name") or query).strip(),
                        }
        except Exception:
            continue
    return None


def _extract_mentioned_district_id(cleaned: str) -> Optional[str]:
    """Check if query mentions one of the 7 district names (including phonetic variants like 'illam')."""
    if not cleaned:
        return None
    district_aliases = {
        "d001": ("kaski", "kashki"),
        "d002": ("kathmandu", "ktm", "katmandu"),
        "d003": ("chitwan", "chitawan"),
        "d004": ("lalitpur",),
        "d005": ("bhaktapur", "baktapur"),
        "d006": ("mustang",),
        "d007": ("ilam", "illam", "elam"),
    }
    for d_id, aliases in district_aliases.items():
        for alias in aliases:
            if re.search(rf"\b{re.escape(alias)}\b", cleaned):
                return d_id
    return None


def resolve_place_in_trained_districts(
    query: Any,
    latitude: Any = None,
    longitude: Any = None,
    destinations_df: Any = None,
    districts_df: Any = None,
    attractions_df: Any = None,
) -> Optional[dict[str, Any]]:
    """
    Universal destination resolver for SmartTrip AI's 7 trained districts.

    Resolves:
    1. Any destination in destinations.csv
    2. Any place, trek, base camp, village, municipality, or landmark in DISTRICT_PLACES_GAZETTEER (exact, phonetic, fuzzy)
    3. Any attraction name in attractions.csv (exact, substring, phonetic)
    4. Any of the 7 districts in districts.csv (including compound phrases like "Some place in Illam")
    5. Any (latitude, longitude) falling inside the 7 district polygon boundaries
    6. Live Nepal-bounded geocoding fallback checked against the 7 district boundaries
    """
    import pandas as pd

    cleaned = normalize_place_text(query)
    if not cleaned and (latitude is None or longitude is None):
        return None

    # Fast reject if query is an explicitly known out-of-scope city/district
    if cleaned in OUT_OF_SCOPE_PLACES or nepali_phonetic_key(cleaned) in _OUT_OF_SCOPE_PHONETIC:
        return None

    mentioned_district_id = _extract_mentioned_district_id(cleaned)

    # 1. Check Gazetteer for exact, alias, phonetic, or fuzzy match
    gazetteer_hit = match_gazetteer_place(str(query or ""))
    if gazetteer_hit is not None:
        dest_id = str(gazetteer_hit["destination_id"]).strip().lower()
        district_id = str(gazetteer_hit["district_id"]).strip().lower()
        lat = float(gazetteer_hit["latitude"])
        lon = float(gazetteer_hit["longitude"])
        # If caller supplied valid coordinates inside the same district within 15km, keep exact coordinates
        if is_within_nepal_bounds(latitude, longitude):
            c_lat, c_lon = float(latitude), float(longitude)
            dist = haversine_km(lat, lon, c_lat, c_lon)
            if dist is not None and dist <= 15.0:
                lat, lon = c_lat, c_lon

        dest_series = pd.Series({
            "destination_id": dest_id,
            "destination_name": gazetteer_hit["name"],
            "district_id": district_id,
            "latitude": lat,
            "longitude": lon,
            "destination_type": gazetteer_hit.get("category", "Destination"),
            "description": gazetteer_hit.get("description", ""),
        })
        return {
            "type": "destination",
            "destination": dest_series,
            "district_id": district_id,
            "name": gazetteer_hit["name"],
            "boundary_matched": True,
        }

    # 2. Check attractions_df (if user typed an attraction name like "Phewa Lake" or "Bhaludhunga Pine Park")
    if attractions_df is not None and not getattr(attractions_df, "empty", True) and cleaned:
        query_pk = nepali_phonetic_key(cleaned)
        for _, row in attractions_df.iterrows():
            att_name = normalize_place_text(row.get("attraction_name", ""))
            if not att_name or len(att_name) < 3:
                continue
            att_pk = nepali_phonetic_key(att_name)
            if (
                att_name == cleaned
                or (len(cleaned) >= 4 and (cleaned in att_name or att_name in cleaned))
                or (len(query_pk) >= 5 and (query_pk == att_pk or query_pk in att_pk))
            ):
                dest_id = str(row.get("destination_id") or "").strip().lower()
                district_id = str(row.get("district_id") or "").strip().lower()
                if not district_id and destinations_df is not None and not destinations_df.empty:
                    d_rows = destinations_df[
                        destinations_df["destination_id"].astype(str).str.strip().str.lower() == dest_id
                    ]
                    if not d_rows.empty:
                        district_id = str(d_rows.iloc[0].get("district_id") or "").strip().lower()
                if district_id in TRAINED_DISTRICT_META:
                    meta = TRAINED_DISTRICT_META[district_id]
                    lat = row.get("latitude")
                    lon = row.get("longitude")
                    try:
                        lat_f = float(lat) if lat is not None and math.isfinite(float(lat)) else meta["latitude"]
                        lon_f = float(lon) if lon is not None and math.isfinite(float(lon)) else meta["longitude"]
                    except (TypeError, ValueError):
                        lat_f, lon_f = meta["latitude"], meta["longitude"]
                    dest_series = pd.Series({
                        "destination_id": dest_id or meta["default_destination_id"],
                        "destination_name": str(row.get("attraction_name") or query).strip(),
                        "district_id": district_id,
                        "latitude": lat_f,
                        "longitude": lon_f,
                        "destination_type": str(row.get("category") or "Attraction"),
                        "description": str(row.get("description") or ""),
                    })
                    return {
                        "type": "destination",
                        "destination": dest_series,
                        "district_id": district_id,
                        "name": str(row.get("attraction_name") or query).strip(),
                        "boundary_matched": True,
                    }

    # 3. Check if caller provided coordinates inside one of the 7 district polygon boundaries
    if is_within_nepal_bounds(latitude, longitude):
        boundary_hit = resolve_district_by_coordinates(
            latitude,
            longitude,
            destinations_df=destinations_df,
        )
        # If the query explicitly names a different trained district (e.g. "Some village in Illam")
        # than the caller's coordinates (e.g. stale Kathmandu coords), prefer the named district!
        if boundary_hit is not None and (
            mentioned_district_id is None or boundary_hit["district_id"] == mentioned_district_id
        ):
            district_id = boundary_hit["district_id"]
            display_name = str(query or "").strip() or boundary_hit["nearest_destination_name"]
            dest_series = pd.Series({
                "destination_id": boundary_hit["nearest_destination_id"],
                "destination_name": display_name,
                "district_id": district_id,
                "latitude": boundary_hit["latitude"],
                "longitude": boundary_hit["longitude"],
                "destination_type": "Geo-Boundary Destination",
                "description": (
                    f"{display_name} in {boundary_hit['district_name']} District "
                    f"(near {boundary_hit['nearest_destination_name']})."
                ),
            })
            return {
                "type": "destination",
                "destination": dest_series,
                "district_id": district_id,
                "name": display_name,
                "boundary_matched": True,
            }

    # 4. Check if query mentions one of the 7 district names (e.g. "Some village in Kaski" or "Baldhunga in Illam")
    if mentioned_district_id is not None:
        meta = TRAINED_DISTRICT_META[mentioned_district_id]
        display_name = str(query).strip()
        dest_series = pd.Series({
            "destination_id": meta["default_destination_id"],
            "destination_name": display_name,
            "district_id": mentioned_district_id,
            "latitude": meta["latitude"],
            "longitude": meta["longitude"],
            "destination_type": "District Destination",
            "description": f"{display_name} in {meta['district_name']} District.",
        })
        return {
            "type": "destination",
            "destination": dest_series,
            "district_id": mentioned_district_id,
            "name": display_name,
            "boundary_matched": True,
        }

    # 5. Live Nepal-bounded geocoding fallback checked against our 7 district boundaries
    if cleaned:
        geocoded = _geocode_nepal_place(str(query))
        if geocoded is not None:
            district_id = geocoded["district_id"]
            meta = TRAINED_DISTRICT_META[district_id]
            boundary_hit = resolve_district_by_coordinates(
                geocoded["latitude"],
                geocoded["longitude"],
                destinations_df=destinations_df,
            )
            near_dest_id = (
                boundary_hit["nearest_destination_id"]
                if boundary_hit
                else meta["default_destination_id"]
            )
            display_name = str(query).strip() or geocoded["name"]
            dest_series = pd.Series({
                "destination_id": near_dest_id,
                "destination_name": display_name,
                "district_id": district_id,
                "latitude": geocoded["latitude"],
                "longitude": geocoded["longitude"],
                "destination_type": "Geo-Boundary Destination",
                "description": f"{display_name} in {meta['district_name']} District.",
            })
            return {
                "type": "destination",
                "destination": dest_series,
                "district_id": district_id,
                "name": display_name,
                "boundary_matched": True,
            }

    return None


def district_id_for_destination_or_coords(
    destination: Any = None,
    latitude: Any = None,
    longitude: Any = None,
) -> Optional[str]:
    """Quick helper for AccommodationKNN and TransportationService to determine district_id."""
    if destination:
        cleaned = normalize_place_text(destination)
        for d_id, meta in TRAINED_DISTRICT_META.items():
            if cleaned == meta["district_name"].lower() or cleaned in meta["hotel_cities"]:
                return d_id
        hit = match_gazetteer_place(str(destination))
        if hit:
            return hit["district_id"]
        mentioned = _extract_mentioned_district_id(cleaned)
        if mentioned:
            return mentioned
    if is_within_nepal_bounds(latitude, longitude):
        b_hit = resolve_district_by_coordinates(latitude, longitude)
        if b_hit:
            return b_hit["district_id"]
    return None
