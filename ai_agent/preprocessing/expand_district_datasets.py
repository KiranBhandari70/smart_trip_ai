# Dataset enrichment script that expands Smart Trip AI's seven trained districts with curated destinations and activities.
# It appends real trekking, heritage, nature, food, and seasonal records to the processed CSV files and rebuilds attraction features.

from __future__ import annotations

from pathlib import Path
import pandas as pd

from preprocessing.feature_engineering import SmartTripFeatureEngineer

# Resolve the ai_agent root directory and processed CSV folder path.
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"


# Curated list of 34 additional Nepal destinations across Kaski, Kathmandu, Chitwan, Lalitpur, Bhaktapur, Mustang, and Ilam.
NEW_DESTINATIONS = [
    ("DEST072", "D001", "Annapurna Base Camp", "Trekking / Himalayan Base Camp", "Iconic 4,130 m glacial amphitheater in northern Kaski surrounded by Annapurna I (8,091 m), Annapurna South, Hiunchuli, and Machhapuchhre.", 28.5300, 83.8780, "3-5 days"),
    ("DEST073", "D001", "Machhapuchhre Base Camp", "Trekking / Alpine Base Camp", "High-altitude alpine sanctuary gateway at 3,700 m directly beneath sacred Mount Machhapuchhre (Fishtail) in Kaski.", 28.5255, 83.9080, "2-4 days"),
    ("DEST074", "D001", "Mardi Himal", "Trekking / Ridge Viewpoint", "Spectacular high-ridge trekking destination in Kaski offering close-up views of Machhapuchhre, Annapurna South, and Hiunchuli from High Camp and Base Camp.", 28.4744, 83.9272, "3-4 days"),
    ("DEST075", "D001", "Ghandruk", "Village / Trekking & Cultural Hub", "Renowned stone-slabbed Gurung heritage village in Kaski with panoramic Annapurna views, museums, traditional homestays, and trekking trails.", 28.3769, 83.8097, "2-3 days"),
    ("DEST076", "D001", "Chhomrong & Jhinu Danda", "Mountain Gateway & Hot Springs", "Final permanent Gurung settlement before the Annapurna Sanctuary, paired with Jhinu Danda's natural riverside thermal springs along the Modi Khola.", 28.4189, 83.8211, "2-3 days"),
    ("DEST077", "D001", "Dhampus & Australian Camp", "Hill / Viewpoint / Short Trek", "Scenic Gurung ridge village and neighbouring forest meadow viewpoint (Thulo Kharka) offering sweeping Himalayan sunrises above Pokhara Valley.", 28.3106, 83.8569, "1-2 days"),
    ("DEST078", "D001", "Sikles & Kapuche Lake", "Village / Glacier Lake / Ecotourism", "Historic Gurung hillside town in Madi (Kaski) and gateway to Kapuche Glacier Lake (2,546 m), the world's lowest-altitude glacial lake.", 28.3586, 84.1047, "2-4 days"),
    ("DEST079", "D001", "Khumai Danda & Korchan", "Ridge Viewpoint / Hiking", "Dramatic 3,245 m ridge viewpoint on the Great Machhapuchhre Trail directly facing the southern pyramid of Fishtail Peak.", 28.3970, 83.9350, "2-3 days"),
    ("DEST080", "D001", "Kori Danda & Tangting", "Alpine Ridge & Gurung Heritage", "High alpine meadow ridge (3,800 m) and traditional Tangting Gurung village overlooking Annapurna II and Lamjung Himal.", 28.4200, 84.1150, "3-4 days"),
    ("DEST081", "D001", "Pumdikot & World Peace Pagoda Ridge", "Hilltop Monument & Viewpoint", "Southern hill ridge overlooking Phewa Lake and Pokhara Valley, home to the 51-ft Pumdikot Shiva Statue and Shanti Stupa.", 28.1872, 83.9278, "1 day"),
    ("DEST082", "D001", "Lwang Ghalel & Astam Village", "Tea Garden, Canyoning & Eco-Village", "Community-run organic high-hill tea gardens, canyoning waterfalls, and tranquil Astam eco-village ridge north of Pokhara.", 28.3380, 83.8820, "1-2 days"),
    ("DEST083", "D001", "Landruk & Tadapani", "Trekking Villages & Rhododendron Forest", "Terraced Modi Khola hillside settlement of Landruk and the high rhododendron forest ridge of Tadapani linking Ghandruk and ABC trails.", 28.3711, 83.8289, "2 days"),

    ("DEST084", "D002", "Sundarijal & Chisapani", "Nature / Waterfall & Hiking Gateway", "Cascading waterfalls, granite canyons, water reservoir, and eastern Shivapuri National Park trailhead leading to Mulkharka and Chisapani.", 27.7725, 85.4264, "1-2 days"),
    ("DEST085", "D002", "Sankhu & Bajrayogini", "Heritage Newar Town & Pilgrimage Site", "Ancient Newar trade settlement in northeastern Kathmandu (Shankharapur), famous for Salinadi river rituals and the hilltop Bajrayogini temple.", 27.7314, 85.4628, "1 day"),
    ("DEST086", "D002", "Pharping & Champadevi Hill", "Religious Caves, Monasteries & Rim Hike", "Sacred Buddhist cave sanctuary of Guru Rinpoche (Asura & Yanglesho caves), Tibetan monasteries, Sheshnarayan, and the Champadevi ridge hike.", 27.6167, 85.2833, "1-2 days"),
    ("DEST087", "D002", "Chobhar Gorge & Taudaha Lake", "Geological Gorge & Natural Wetland", "Limestone gorge cleaved by Manjushree with Manjushree Park and Adinath temple, paired with Taudaha's natural migratory-bird lake.", 27.6517, 85.2939, "1 day"),
    ("DEST088", "D002", "Dahachok & White Gumba", "Historic Ridge Viewpoint & Monastery", "Western Kathmandu Valley rim spanning Kalu Pandey's historic burial fort at Dahachok, Switzerland Park, and Druk Amitabha Mountain (White Gumba).", 27.7120, 85.2350, "1 day"),

    ("DEST089", "D003", "Madi Valley & Someshwor", "Eco-Tourism Valley & Cultural Heritage", "Scenic southern Chitwan valley ringed by national park forests and Someshwor hills, featuring Baikuntha Tal, Someshwor Kalika Fort, and Tharu homestays.", 27.4600, 84.3100, "2 days"),
    ("DEST090", "D003", "Upardangadhi & Chepang Hill Trail", "Historic Hill Fort & Cultural Trek", "18th-century stone mountain fort above Shaktikhor along Chitwan's Mahabharat range and indigenous Chepang cultural trail.", 27.7760, 84.5680, "2 days"),
    ("DEST091", "D003", "Jalbire Waterfall & Kurintar", "Waterfall, Canyoning & River Hub", "Northern Chitwan adventure zone featuring the 102 m Lamo Jharana (Jalbire Waterfall), Trishuli river rafting camps, and Kurintar hills.", 27.8010, 84.4690, "1-2 days"),
    ("DEST092", "D003", "Patihani & Jagatpur", "Rapti Riverfront & Safari Gateway", "Central-western Chitwan safari belt along the Rapti River featuring Patihani Umbrella Street, Tharu villages, and Kasara forest access.", 27.5580, 84.3350, "1-2 days"),

    ("DEST093", "D004", "Phulchoki Hill", "Mountain Peak / Nature & Birdwatching", "Highest summit encircling Kathmandu Valley (2,782 m) in Lalitpur, celebrated for rhododendron forests, 300+ bird species, and Phulchoki Mai shrine.", 27.5711, 85.4056, "1 day"),
    ("DEST094", "D004", "Lakuri Bhanjyang & Lamatar", "Hill Station / Viewpoint & Hiking", "Scenic eastern Lalitpur ridge offering sunrise views over the Kathmandu Valley, paragliding, pine forest picnics, and ridge hikes.", 27.6140, 85.4150, "1 day"),
    ("DEST095", "D004", "Lele, Tika Bhairab & Bhattedanda", "Rural Valley, Pilgrimage & Ridge Viewpoint", "Southern Lalitpur valley shrines at Lele and Tika Bhairab leading up to the Himalayan radar viewpoint at Bhattedanda and Tinpane Bhanjyang.", 27.5670, 85.3350, "1-2 days"),
    ("DEST096", "D004", "Gotikhel & Simba Falls", "Waterfall, Pilgrimage & Eco-Trail", "Forested hills of southern Lalitpur (Mahankal) featuring the five-tiered Simba Waterfall at Manikhel, Vaitarni Dham, and Kaleshwor Mahadev.", 27.4950, 85.3750, "1-2 days"),

    ("DEST097", "D005", "Ranikot, Ghyampedanda & Pilot Baba", "Hilltop Viewpoint, Zipline & Spiritual Ridge", "Forested southern ridge of Bhaktapur above Suryabinayak offering Pilot Baba Ashram, Ghyampedanda zipline, Ranikot Gadhi, and Anantalingeshwor.", 27.6280, 85.4320, "1 day"),
    ("DEST098", "D005", "Sanga (Kailashnath Mahadev)", "Monumental Religious Landmark & Hilltop", "Eastern hill pass of Bhaktapur crowned by the 143-ft Kailashnath Mahadev statue, one of the tallest Shiva monuments in the world.", 27.6439, 85.4744, "1 day"),
    ("DEST099", "D005", "Doleshwor Mahadev (Sipadole)", "Sacred Pilgrimage Shrine", "Revered Hindu pilgrimage complex in Sipadole, Suryabinayak, officially recognized as the head part of Kedarnath Jyotirlinga.", 27.6380, 85.4460, "1 day"),

    ("DEST100", "D006", "Dhumba Lake & Kuchab Terenga", "Sacred Alpine Lake & Monastery", "Emerald heart-shaped alpine lake at the base of Nilgiri Himal near Thini and Jomsom, paired with the hilltop Kuchab Terenga monastery.", 28.7580, 83.7110, "1 day"),
    ("DEST101", "D006", "Kalopani, Lete & Titi Lake", "Deepest Gorge, Pine Forest & Alpine Lake", "Lower Mustang gateway in Thasang where the Kali Gandaki runs between Dhaulagiri and Annapurna I, featuring Titi Lake and Dhaulagiri Icefall views.", 28.6410, 83.6010, "1-2 days"),
    ("DEST102", "D006", "Lupra (Lubra) Bon Village", "Ancient Pre-Buddhist Bon Heritage Village", "Hidden canyon settlement between Jomsom and Muktinath preserving Mustang's ancient pre-Buddhist Bon religion and monastery.", 28.8050, 83.7920, "1 day"),
    ("DEST103", "D006", "Chhoser Sky Caves & Kora La Border", "Ancient Sky Caves & Trans-Himalayan Plateau", "Five-storey prehistoric cliff-carved Shija Jhong sky caves, rock-built Garphu and Nyiphuk monasteries in Chhoser, and the 4,660 m Kora La plateau.", 29.2280, 83.9720, "1-2 days"),

    ("DEST104", "D007", "Pashupatinagar & Karfok", "Border Market, Tea Hills & Pine Ridge", "Eastern Ilam border town and Suryodaya pine ridge known for Himalayan cheese factories, border markets, Karfok forest, and Sano Pathibhara.", 26.9350, 88.1250, "1-2 days"),
    ("DEST105", "D007", "Panitar Tea Garden & Todke Waterfall", "Rolling Tea Estates & High Cascade", "Picturesque terraced tea hills of Panitar in Deumai and the 280-ft two-tiered Todke Waterfall (Todke Jharana) near Mabu in Ilam.", 26.9300, 87.8100, "1-2 days"),
]


# Builds and returns structured attraction dictionaries with coordinates and visit hours for every expanded destination.
def _generate_new_attractions() -> list[dict]:
    # Map each new destination ID to four curated local attractions with category, best season, GPS coordinates, and duration.
    specs = {
        "DEST072": [
            ("Annapurna Base Camp Sanctuary Viewpoint", "Viewpoint", "360-degree high-altitude amphitheater viewpoint at 4,130 m surrounded by Annapurna I, Annapurna South, Hiunchuli, and Machhapuchhre.", "Autumn, Spring", 28.5305, 83.8782, "1-2 hours", 1.5),
            ("Annapurna South Glacier Moraine Trail", "Hiking", "Scenic alpine trail along the lateral glacial moraine offering dramatic icefall and sanctuary views at Annapurna Base Camp.", "Autumn, Spring", 28.5290, 83.8765, "1-2 hours", 1.5),
            ("Annapurna Sanctuary Memorial Chorten", "Cultural", "Prayer-flag draped memorial stupas and alpine ridge overlooking the Annapurna Glacier basin.", "Autumn, Spring", 28.5312, 83.8790, "45-60 min", 1.0),
            ("Deurali & Hinku Cave Alpine Gorge", "Nature", "Dramatic high-valley rock overhangs, waterfalls, and avalanche corridor between Deurali and the Annapurna Sanctuary.", "Autumn, Spring", 28.5020, 83.8930, "1-2 hours", 1.5),
        ],
        "DEST073": [
            ("Machhapuchhre Base Camp Sunrise Ridge", "Viewpoint", "Alpine viewpoint at 3,700 m directly beneath the sacred unclimbed spire of Mt. Machhapuchhre (Fishtail).", "Autumn, Spring", 28.5255, 83.9080, "1-2 hours", 1.5),
            ("MBC to ABC Glacial Valley Walk", "Hiking", "High-altitude alpine meadow and moraine walking trail connecting Machhapuchhre Base Camp to Annapurna Base Camp.", "Autumn, Spring", 28.5275, 83.8930, "1.5-2 hours", 1.75),
            ("Fishtail West Face Meadow", "Nature", "High alpine pasture carpeted with wild primulas and snow-fed streams at the base of Machhapuchhre.", "Autumn, Spring", 28.5240, 83.9100, "1 hour", 1.0),
            ("Modi Khola Upper Canyon Trail", "Hiking", "Scenic trekking path following the glacial headwaters of the Modi Khola below MBC.", "Autumn, Spring", 28.5150, 83.9020, "1-2 hours", 1.5),
        ],
        "DEST074": [
            ("Mardi Himal Base Camp Viewpoint (4,500m)", "Viewpoint", "High alpine ridge viewpoint right below Mardi Himal and the southwestern buttress of Machhapuchhre.", "Autumn, Spring", 28.4744, 83.9272, "1.5-2 hours", 1.75),
            ("Mardi Himal High Camp Ridge", "Hiking", "Iconic alpine ridge settlement at 3,580 m with sweeping sunrises over Annapurna South and Hiunchuli.", "Autumn, Spring", 28.4520, 83.9220, "1-2 hours", 1.5),
            ("Badal Danda Cloud Ridge", "Viewpoint", "Grassy ridge above the cloud line offering simultaneous views of the Modi Khola and Mardi valleys.", "Autumn, Spring", 28.4310, 83.9180, "1-1.5 hours", 1.25),
            ("Forest Camp & Low Camp Rhododendron Trail", "Nature", "Moss-draped oak and rhododendron cloud-forest trail on the lower Mardi Himal ridge.", "Autumn, Spring", 28.4020, 83.9050, "1-2 hours", 1.5),
        ],
        "DEST075": [
            ("Ghandruk Gurung Heritage Village Core", "Cultural", "Flagstone lanes, slate-roofed houses, and panoramic terraces facing Annapurna South and Hiunchuli.", "Year-round", 28.3769, 83.8097, "1-2 hours", 1.5),
            ("Old Gurung Museum Ghandruk", "Heritage", "Traditional Gurung house museum showcasing indigenous tools, textiles, jewelry, and mountain heritage.", "Year-round", 28.3775, 83.8090, "1 hour", 1.0),
            ("Ghandruk Meshrom Baraha Temple & Viewpoint", "Religious", "Hilltop shrine and sunrise viewpoint at the upper edge of Ghandruk village.", "Year-round", 28.3790, 83.8080, "1 hour", 1.0),
            ("Kimche-Ghandruk Stone Staircase Trail", "Hiking", "Classic terraced hillside walking route with views of the Modi Khola gorge and snow peaks.", "Autumn, Spring", 28.3710, 83.8110, "1-1.5 hours", 1.25),
        ],
        "DEST076": [
            ("Chhomrong Gurung Gateway Village", "Cultural", "Largest upper Modi Khola settlement facing the towering southern face of Annapurna South and Fishtail.", "Autumn, Spring", 28.4189, 83.8211, "1-2 hours", 1.5),
            ("Jhinu Danda Natural Hot Springs", "Nature", "Geothermal riverside stone pools beside the wooded banks of the Modi Khola below Jhinu Danda.", "Year-round", 28.4070, 83.8250, "1.5-2 hours", 1.75),
            ("Chhomrong-Sinuwa Suspension Bridge & Ridge", "Hiking", "High suspension bridge and stone-stepped trail ascending toward Sinuwa and Bamboo.", "Autumn, Spring", 28.4270, 83.8280, "1-1.5 hours", 1.25),
            ("Jhinu Khola Long Suspension Bridge", "Viewpoint", "Dramatic high suspension bridge spanning the forested gorge between New Bridge and Jhinu Danda.", "Year-round", 28.4020, 83.8240, "45-60 min", 1.0),
        ],
        "DEST077": [
            ("Australian Camp (Thulo Kharka) Meadow Viewpoint", "Viewpoint", "Open forest clearing at 2,060 m famous for golden sunrises across Dhaulagiri, Annapurna, and Manaslu.", "Autumn, Spring", 28.3040, 83.8380, "1-2 hours", 1.5),
            ("Dhampus Gurung Ridge Village", "Cultural", "Traditional hillside Gurung village with stone cottages, millet terraces, and mountain vistas.", "Year-round", 28.3106, 83.8569, "1-1.5 hours", 1.25),
            ("Pothana Forest Trail & Teahouses", "Hiking", "Peaceful rhododendron and oak woodland walk linking Australian Camp, Pothana, and Pitam Deurali.", "Autumn, Spring", 28.3180, 83.8440, "1-2 hours", 1.5),
            ("Dhampus Sunrise Tower & Ridge", "Viewpoint", "Panoramic ridge crest above Dhampus overlooking the Seti and Yangdi river valleys.", "Autumn, Spring", 28.3130, 83.8550, "1 hour", 1.0),
        ],
        "DEST078": [
            ("Sikles Gurung Heritage Village", "Cultural", "Historic terraced Gurung town in Madi Rural Municipality known for slate architecture and eco-museum.", "Autumn, Spring", 28.3586, 84.1047, "1.5-2 hours", 1.5),
            ("Kapuche Glacier Lake (2,546m)", "Nature", "Turquoise alpine lake fed by Annapurna II and IV avalanches, recognized as the world's lowest glacier lake.", "Autumn, Spring", 28.4450, 84.1180, "1.5-2 hours", 1.75),
            ("Huguchaur (Hugu Goth) Valley Meadow", "Hiking", "Scenic riverside pasture and waterfall corridor along the trail between Sikles and Kapuche Lake.", "Autumn, Spring", 28.4100, 84.1100, "1-1.5 hours", 1.25),
            ("Sikles Park & Rising Dada Viewpoint", "Viewpoint", "Hilltop tower above Sikles offering close-up views of Lamjung Himal and Annapurna II.", "Autumn, Spring", 28.3620, 84.1060, "1 hour", 1.0),
        ],
        "DEST079": [
            ("Khumai Danda Ridge Viewpoint (3,245m)", "Viewpoint", "Dramatic high-altitude ridge camp directly below the southern face of Mount Machhapuchhre.", "Autumn, Spring", 28.3970, 83.9350, "1.5-2 hours", 1.5),
            ("Korchan Peak Sunrise Ridge (3,700m)", "Hiking", "Alpine crest above Khumai Danda providing unobstructed 180-degree views of the Annapurna massif.", "Autumn, Spring", 28.4120, 83.9380, "1.5-2 hours", 1.75),
            ("Hile Kharka & Rhododendron Forest Trail", "Nature", "Forested pasture trail ascending from Ghachowk and Mirsa along the Great Machhapuchhre Trail.", "Autumn, Spring", 28.3650, 83.9340, "1-1.5 hours", 1.25),
            ("Sardikhola Hot Spring & Gorge", "Nature", "Natural riverside thermal pool and Seti tributary gorge at the eastern base of the Khumai ridge.", "Year-round", 28.3420, 83.9480, "1 hour", 1.0),
        ],
        "DEST080": [
            ("Kori Danda Alpine Meadow (3,800m)", "Viewpoint", "Rolling high-altitude pastures above Sikles with towering views of Annapurna II, Lamjung Himal, and Manaslu.", "Autumn, Spring", 28.4200, 84.1150, "1.5-2 hours", 1.75),
            ("Tangting Gurung Community Village", "Cultural", "Authentic hillside Gurung settlement opposite Sikles known for warm community homestays and organic food.", "Year-round", 28.3450, 84.0920, "1-2 hours", 1.5),
            ("Krapu Danda Ridge Viewpoint", "Viewpoint", "Forested ridge and camp above Tangting offering sunrise vistas across the Madi River valley.", "Autumn, Spring", 28.3650, 84.0850, "1-1.5 hours", 1.25),
            ("Namun La Lower Alpine Trail", "Hiking", "Historic trans-mountain sheep-herding trail climbing from Tangting toward Kori Danda.", "Autumn, Spring", 28.3900, 84.1020, "1-2 hours", 1.5),
        ],
        "DEST081": [
            ("Pumdikot Mahadev Statue & Viewpoint", "Viewpoint", "Monumental 51-ft Shiva statue atop Pumdikot Hill (1,500 m) overlooking Phewa Lake, Pokhara, and the Annapurna range.", "Year-round", 28.1872, 83.9278, "1-2 hours", 1.5),
            ("Pumdikot to Shanti Stupa Forest Ridge Walk", "Hiking", "Scenic hilltop forest path connecting Pumdikot Shiva Statue with the World Peace Pagoda.", "Year-round", 28.1920, 83.9360, "1-1.5 hours", 1.25),
            ("Shanti Stupa South Lake View Terrace", "Religious", "Panoramic Buddhist stupa terrace offering bird's-eye views of Phewa Lake and Pokhara city.", "Year-round", 28.1970, 83.9440, "1 hour", 1.0),
            ("Raniban Forest Queen's Park Trail", "Nature", "Protected lush broadleaf forest descending from the Peace Pagoda ridge to the southern shore of Phewa Lake.", "Year-round", 28.1990, 83.9480, "1-1.5 hours", 1.25),
        ],
        "DEST082": [
            ("Lwang Ghalel Organic Tea Garden", "Nature", "High-altitude community tea plantation at 1,500 m overlooking the Modi and Mardi valleys with Annapurna views.", "Year-round", 28.3380, 83.8820, "1.5-2 hours", 1.5),
            ("Lwang Ghalel Canyoning Waterfall", "Adventure", "Natural rock-face cascades near Lwang village popular for guided canyoning and waterfall rappelling.", "Autumn, Spring", 28.3410, 83.8850, "1.5-2 hours", 1.75),
            ("Lwang Gurung Community Homestay Village", "Cultural", "Model ACAP Gurung heritage village with traditional slate houses and evening cultural dances.", "Year-round", 28.3360, 83.8800, "1-1.5 hours", 1.25),
            ("Astam Eco-Village Sunset Ridge", "Viewpoint", "Tranquil hilltop eco-village between Hemja and Dhampus famed for organic farmstays and Himalayan sunsets.", "Year-round", 28.2820, 83.8950, "1-1.5 hours", 1.25),
        ],
        "DEST083": [
            ("Landruk Terraced Hillside Village", "Cultural", "Scenic Gurung and Magar trekking village on the eastern bank of the Modi Khola facing Ghandruk.", "Year-round", 28.3711, 83.8289, "1-1.5 hours", 1.25),
            ("Tadapani Rhododendron Ridge Viewpoint", "Viewpoint", "High forest clearing (2,630 m) offering close-up sunrise views of Annapurna South, Hiunchuli, and Fishtail.", "Autumn, Spring", 28.3960, 83.7660, "1.5-2 hours", 1.5),
            ("Tolka & Bheri Kharka Forest Trail", "Hiking", "Stone-paved trekking path winding through oak Forests, streams, and terraced farms between Landruk and Pitam Deurali.", "Autumn, Spring", 28.3520, 83.8350, "1-2 hours", 1.5),
            ("Chuile & Meshar Forest Meadow", "Nature", "Quiet rhododendron woodland clearing above Ghandruk and Tadapani teeming with Himalayan birdlife.", "Autumn, Spring", 28.3910, 83.7820, "1-1.5 hours", 1.25),
        ],
        "DEST084": [
            ("Sundarijal Waterfall & Granite Gorge", "Nature", "Series of roaring cascades, giant river boulders, and crystal pools at the entrance to Shivapuri National Park.", "Year-round", 27.7725, 85.4264, "1-2 hours", 1.5),
            ("Sundarijal Reservoir & Sundarimai Shrine", "Religious", "Historic hydroelectric water catchment dam and forest shrine to Goddess Sundarimai.", "Year-round", 27.7760, 85.4250, "1 hour", 1.0),
            ("Mulkharka Tamang Village Trail", "Hiking", "Stone-stepped park trail climbing above Sundarijal through Tamang terraced homesteads with Kathmandu Valley views.", "Autumn, Spring", 27.7850, 85.4280, "1.5-2 hours", 1.5),
            ("Chisapani Rim Viewpoint Trailhead", "Viewpoint", "Northern Shivapuri ridge trailhead overlooking the snow peaks of Jugal, Ganesh Himal, and Langtang.", "Autumn, Spring", 27.8050, 85.4350, "1.5-2 hours", 1.75),
        ],
        "DEST085": [
            ("Bajrayogini Hilltop Temple Complex", "Religious", "16th-century Malla pagoda temple hidden in pine forest above Sankhu, sacred to both Newar Buddhists and Hindus.", "Year-round", 27.7420, 85.4650, "1-2 hours", 1.5),
            ("Sankhu Historic Newar Town & Gates", "Heritage", "Ancient Lichhavi-era trade town with traditional brick streets, carved wooden windows, and ceremonial city gates.", "Year-round", 27.7314, 85.4628, "1-1.5 hours", 1.25),
            ("Salinadi (Sali Nadi) Swasthani River Shrine", "Religious", "Sacred river ghats beside Sankhu where the month-long Swasthani Brata Katha pilgrimage takes place each winter.", "Year-round", 27.7280, 85.4640, "1 hour", 1.0),
            ("Bajrayogini Ancient Rock-Cut Caves", "Heritage", "Prehistoric stone-carved meditation chambers and relic shrines adjacent to the Bajrayogini forest courtyard.", "Year-round", 27.7430, 85.4655, "45-60 min", 1.0),
        ],
        "DEST086": [
            ("Asura Cave & Yanglesho Sacred Complex", "Religious", "Cliffside meditation caves where Guru Padmasambhava attained enlightenment, surrounded by prayer flags above Pharping.", "Year-round", 27.6180, 85.2780, "1-1.5 hours", 1.25),
            ("Sheshnarayan Cave Temple & Ponds", "Religious", "Ancient Vishnu shrine tucked beneath limestone stalactites above spring-fed fish ponds in Pharping.", "Year-round", 27.6175, 85.2820, "1 hour", 1.0),
            ("Dollu Tibetan Monastery Valley", "Cultural", "Cluster of serene Tibetan Buddhist monasteries and giant Guru Rinpoche statue in the wooded Dollu valley.", "Year-round", 27.6240, 85.2740, "1-1.5 hours", 1.25),
            ("Champadevi Hill Ridge Trail (2,285m)", "Hiking", "Pine-forested southern valley rim hike between Pharping and Hattiban with panoramic Kathmandu Valley views.", "Autumn, Spring", 27.6380, 85.2680, "1.5-2 hours", 1.75),
        ],
        "DEST087": [
            ("Chobhar Limestone Gorge & Suspension Bridge", "Nature", "Narrow rocky gorge through which the Bagmati exits Kathmandu Valley, crossed by Nepal's historic 1903 iron bridge.", "Year-round", 27.6590, 85.2940, "1 hour", 1.0),
            ("Manjushree Park & Chobhar Cave", "Nature", "Landscaped cliffside park featuring the 33-ft Manjushree statue and subterranean limestone cave passages.", "Year-round", 27.6560, 85.2935, "1-1.5 hours", 1.25),
            ("Taudaha Natural Wetland Lake", "Wildlife", "Mythological Karkotak Nag lake and vital winter habitat for migratory waterfowl and giant carp.", "Year-round", 27.6485, 85.2890, "1-1.5 hours", 1.25),
            ("Adinath Lokeshwor Hilltop Temple", "Religious", "15th-century courtyard temple atop Chobhar village adorned with hundreds of brass vessels offered by devotees.", "Year-round", 27.6640, 85.2920, "1 hour", 1.0),
        ],
        "DEST088": [
            ("Dahachok (Kalu Pandey Danda) View Tower", "Viewpoint", "Western valley ridge and burial monument of Gorkha commander Kalu Pandey with sweeping views of Kathmandu and Ganesh Himal.", "Year-round", 27.7120, 85.2250, "1-1.5 hours", 1.25),
            ("Druk Amitabha Mountain (White Gumba)", "Religious", "Magnificent hilltop Drukpa Kagyu monastery north of Sitapaila featuring golden stupas, murals, and valley views.", "Year-round", 27.7235, 85.2640, "1-1.5 hours", 1.25),
            ("Switzerland Park & Indradaha Ridge", "Nature", "Grassy pine-fringed picnic meadow and mythical Indradaha stone pond along the Dahachok-Chandragiri ridge.", "Year-round", 27.7080, 85.2220, "1-1.5 hours", 1.25),
            ("Ichangu Narayan Temple", "Religious", "One of the four ancient Char Narayan Vishnu temples of Kathmandu Valley nestled in the hills behind Swayambhu.", "Year-round", 27.7290, 85.2680, "1 hour", 1.0),
        ],
        "DEST089": [
            ("Baikuntha Tal & Forest Park Madi", "Nature", "Tranquil forest lake nestled in the southern Chure-Someshwor foothills of Madi Valley in Chitwan.", "Autumn, Winter", 27.4520, 84.3180, "1-1.5 hours", 1.25),
            ("Someshwor Kalika Temple & Hill Fort", "Heritage", "Historic ridge shrine, stone sculptures, and border fort ruins crowning the Someshwor range in Madi.", "Autumn, Winter", 27.4280, 84.2950, "1.5-2 hours", 1.5),
            ("Ayodhyapuri & Pandavnagar Cultural Circuit", "Cultural", "Southern Madi cultural sites and Tharu community settlements bordering Chitwan National Park.", "Year-round", 27.4450, 84.3350, "1-1.5 hours", 1.25),
            ("Rewa Valley Tharu Community Homestay", "Cultural", "Authentic Tharu farming villages in Madi offering traditional architecture, birdwatching, and local cuisine.", "Year-round", 27.4680, 84.3050, "1-1.5 hours", 1.25),
        ],
        "DEST090": [
            ("Upardangadhi Historic Stone Fort", "Heritage", "Well-preserved 18th-century defensive fort at 1,275 m built by Shatrubhanjan Shah overlooking central Chitwan.", "Autumn, Winter", 27.7760, 84.5680, "1.5-2 hours", 1.5),
            ("Shaktikhor Chepang Cultural Museum", "Cultural", "Community museum at the base of the Mahabharat hills documenting the semi-nomadic heritage of the Chepang people.", "Year-round", 27.7220, 84.6050, "1 hour", 1.0),
            ("Chitram Waterfall & Chepang Hill Trail", "Hiking", "Forested ridge trail and mountain cascades linking Shaktikhor, Upardangadhi, and Siraichuli.", "Autumn, Spring", 27.7550, 84.5950, "1.5-2 hours", 1.75),
            ("Kankali Community Forest & View Tower", "Nature", "Lush sal forest reserve and observation tower in eastern Chitwan offering birdwatching and picnic grounds.", "Year-round", 27.6480, 84.5650, "1-1.5 hours", 1.25),
        ],
        "DEST091": [
            ("Jalbire Waterfall (Lamo Jharana)", "Nature", "Spectacular 102 m jungle waterfall and natural plunge pool in Ichhakamana, popular for swimming and canyoning.", "Year-round", 27.8010, 84.4690, "1.5-2 hours", 1.5),
            ("Jalbire Canyoning Rock Cascade", "Adventure", "Guided waterfall abseiling and natural rock-slide adventure down the upper tiers of Lamo Jharana.", "Autumn, Spring", 27.8020, 84.4700, "1.5-2 hours", 1.75),
            ("Kurintar Trishuli River Beach & Cable Car Base", "Adventure", "Scenic Trishuli River gorge hub in northern Chitwan featuring riverside beaches, rafting stops, and cable car access.", "Year-round", 27.8680, 84.5850, "1-1.5 hours", 1.25),
            ("Ichhakamana Mai Hilltop Temple", "Religious", "Historic hilltop Shakti shrine at 1,800 m in Darechok offering panoramic views of the Trishuli valley and Manaslu.", "Autumn, Spring", 27.8450, 84.5520, "1.5-2 hours", 1.5),
        ],
        "DEST092": [
            ("Patihani Umbrella Street & Rapti Riverfront", "Cultural", "Colorful pedestrian promenade and Rapti riverside sunset deck at Patihani on the edge of Chitwan National Park.", "Year-round", 27.5580, 84.3350, "1-1.5 hours", 1.25),
            ("Jagatpur Buffer Zone Safari Corridor", "Wildlife", "Quiet riverine forest and grassland zone along the Rapti River known for one-horned rhino and gharial sightings.", "Autumn, Winter", 27.5520, 84.3150, "1.5-2 hours", 1.75),
            ("Chitwan Tharu Artisans & Homestay Village", "Cultural", "Traditional Tharu mud-plastered homesteads and basket-weaving workshops in Patihani-Jagatpur.", "Year-round", 27.5640, 84.3420, "1-1.5 hours", 1.25),
            ("Rapti Sunset Watchtower Patihani", "Viewpoint", "Timber watchtower overlooking the Rapti River oxbows and core jungle of Chitwan National Park.", "Year-round", 27.5550, 84.3280, "1 hour", 1.0),
        ],
        "DEST093": [
            ("Phulchoki Summit & Phulchoki Mai Shrine (2,782m)", "Viewpoint", "Highest peak on the Kathmandu Valley rim offering sweeping Himalayan views and a hilltop shrine draped in iron tridents.", "Autumn, Spring", 27.5711, 85.4056, "1.5-2 hours", 1.75),
            ("Phulchoki Rhododendron & Oak Cloud Forest", "Nature", "Pristine montane forest sanctuary renowned for wild orchids, flowering rhododendrons, and winter snow.", "Autumn, Spring", 27.5810, 85.3950, "1.5-2 hours", 1.5),
            ("Phulchoki Birdwatching Sanctuary Trail", "Wildlife", "Internationally recognized Important Bird Area hosting Tibetan siskin, cutia, and over 300 resident and migratory bird species.", "Autumn, Spring", 27.5880, 85.3850, "1.5-2 hours", 1.5),
            ("Godawari-Phulchoki Forest Ridge Path", "Hiking", "Scenic mountain walking trail ascending from the Godawari marble foothills toward the Phulchoki ridge.", "Autumn, Spring", 27.5920, 85.3780, "1-1.5 hours", 1.25),
        ],
        "DEST094": [
            ("Lakuri Bhanjyang Sunrise Viewpoint", "Viewpoint", "Pine-clad hill station ridge in eastern Lalitpur with panoramic views of Kathmandu, Lalitpur, Bhaktapur, and the Himalayas.", "Autumn, Spring", 27.6140, 85.4150, "1-1.5 hours", 1.25),
            ("Lakuri Bhanjyang Paragliding & Picnic Ridge", "Adventure", "Grassy hilltop meadows and thermal takeoff slope overlooking the eastern Kathmandu Valley.", "Autumn, Spring", 27.6160, 85.4180, "1.5-2 hours", 1.5),
            ("Lamatar-Lakuri Pine Forest Hiking Trail", "Hiking", "Shaded pine and terraced village walking trail ascending from Lamatar in Mahalaxmi Municipality.", "Year-round", 27.6220, 85.4020, "1-1.5 hours", 1.25),
            ("Siddhipur Traditional Straw-Weaving Village", "Cultural", "Historic Newar settlement near Lamatar famous for handwoven sukul (straw mats) and traditional courtyards.", "Year-round", 27.6420, 85.3720, "1 hour", 1.0),
        ],
        "DEST095": [
            ("Bhattedanda Radar Station Viewpoint", "Viewpoint", "Dramatic southern Lalitpur mountain pass (2,300 m) offering simultaneous views of the Himalayan range and southern river valleys.", "Autumn, Spring", 27.5150, 85.3320, "1.5-2 hours", 1.5),
            ("Tika Bhairab & Lele Saraswati Kunda", "Religious", "Ancient Lichhavi-era rock shrine at the Lele river confluence and sacred Saraswati spring.", "Year-round", 27.5670, 85.3350, "1-1.5 hours", 1.25),
            ("Dalchoki View Tower & Manakamana Shrine", "Viewpoint", "Forested ridge above Lele in Konjyosom featuring a hilltop view tower, pine trails, and Manakamana temple.", "Autumn, Spring", 27.5420, 85.3250, "1-1.5 hours", 1.25),
            ("Santaneshwor Mahadev Hilltop Temple", "Religious", "Sacred hilltop Shiva shrine rising above Thaiba and Jharuwarasi with 360-degree southern valley views.", "Year-round", 27.6050, 85.3420, "1 hour", 1.0),
        ],
        "DEST096": [
            ("Simba Falls (Manikhel Five-Tiered Waterfall)", "Nature", "Lush five-stepped forest cascade at 2,000 m nestled in a cool rhododendron canyon near Manikhel in South Lalitpur.", "Year-round", 27.5120, 85.3880, "1.5-2 hours", 1.5),
            ("Gotikhel & Vaitarni Dham Confluence", "Religious", "Sacred river confluence and pilgrimage town in Mahankal Rural Municipality surrounded by green terraced hills.", "Year-round", 27.4950, 85.3750, "1-1.5 hours", 1.25),
            ("Kaleshwor Mahadev Forest Peak", "Hiking", "Forested hilltop shrine and hiking ridge above Gotikhel offering serene countryside views.", "Autumn, Spring", 27.5080, 85.3650, "1.5-2 hours", 1.5),
            ("Bhardeu Gupteshwor Cave & Tamang Village", "Cultural", "Scenic mountain pass village and natural limestone cave on the road between Lele and Gotikhel.", "Year-round", 27.5350, 85.3620, "1-1.5 hours", 1.25),
        ],
        "DEST097": [
            ("Pilot Baba Ashram & Meditation Ridge", "Religious", "Peaceful hilltop spiritual ashram atop Ghyampedanda surrounded by pine forest and sweeping valley vistas.", "Year-round", 27.6320, 85.4310, "1-1.5 hours", 1.25),
            ("Ghyampedanda Zipline & Sky Cycling Park", "Adventure", "High-ridge adventure park above Suryabinayak offering canopy ziplining, sky-cycling, and giant swings.", "Year-round", 27.6295, 85.4325, "1.5-2 hours", 1.5),
            ("Ranikot Gadhi Historic Ridge Viewpoint", "Viewpoint", "Historic Licchavi/Malla hilltop fort ridge at the junction of Bhaktapur, Lalitpur, and Kavre with Himalayan panoramas.", "Autumn, Spring", 27.6240, 85.4350, "1-1.5 hours", 1.25),
            ("Anantalingeshwor Mahadev Forest Shrine", "Religious", "Ancient Shiva temple and suspension bridge nestled in the wooded Gundu foothills below Ranikot.", "Year-round", 27.6380, 85.4150, "1 hour", 1.0),
        ],
        "DEST098": [
            ("Kailashnath Mahadev 143-ft Shiva Statue", "Religious", "Colossal copper-finished statue of Lord Shiva at Sanga on the eastern rim of Bhaktapur.", "Year-round", 27.6439, 85.4744, "1-1.5 hours", 1.25),
            ("Sanga Hilltop View Park & Suspension Bridge", "Viewpoint", "Hilltop gardens and pedestrian suspension bridge offering views across the Bhaktapur and Banepa valleys.", "Year-round", 27.6450, 85.4730, "1 hour", 1.0),
            ("Chitapol & Sanga Forest Ridge Walk", "Hiking", "Quiet rural walking trail through pine groves and terraced hills linking Sanga and Suryabinayak.", "Autumn, Spring", 27.6490, 85.4620, "1-1.5 hours", 1.25),
            ("Jagati & Hanuman Ghat Heritage Approach", "Heritage", "Eastern historic brick gateway into Bhaktapur leading toward Dattatreya and Pottery squares.", "Year-round", 27.6650, 85.4420, "1 hour", 1.0),
        ],
        "DEST099": [
            ("Doleshwor Mahadev Main Kedarnath Shrine", "Religious", "Sacred stone lingam complex in Sipadole revered as the head part of Lord Kedarnath.", "Year-round", 27.6380, 85.4460, "1-1.5 hours", 1.25),
            ("Sipadole Forest Walk & Valley Viewpoint", "Nature", "Tranquil pine-forested hillside trail connecting Suryabinayak Ganesh Temple to Doleshwor Mahadev.", "Year-round", 27.6440, 85.4380, "1-1.5 hours", 1.25),
            ("Aashapuri Mahadev Forest Stream Shrine", "Religious", "Secluded woodland Shiva temple tucked in a stream valley on the southern border of Sipadole and Sanga.", "Year-round", 27.6280, 85.4580, "1-1.5 hours", 1.25),
            ("Nankhel Terraced Countryside Trail", "Hiking", "Rural agricultural walking route through traditional brick farmhouses on the southern slopes of Bhaktapur.", "Year-round", 27.6480, 85.4510, "1 hour", 1.0),
        ],
        "DEST100": [
            ("Dhumba Lake Sacred Emerald Basin", "Nature", "Crystal-clear alpine lake at 2,830 m ringed by prayer flags beneath the icy north face of Nilgiri Himal.", "Autumn, Spring", 28.7580, 83.7110, "1-1.5 hours", 1.25),
            ("Kuchab Terenga Gompa Hilltop Monastery", "Religious", "Centuries-old Nyingma Buddhist monastery perched on a ridge above Dhumba Lake housing Guru Rinpoche relics.", "Autumn, Spring", 28.7595, 83.7135, "1 hour", 1.0),
            ("Thini Old Bon Village & Gharab Dzong Ruins", "Heritage", "Ancient stone-built Thakali village and medieval fort ruins overlooking the Kali Gandaki valley and Jomsom.", "Autumn, Spring", 28.7649, 83.7082, "1-1.5 hours", 1.25),
            ("Jomsom-Thini-Dhumba Suspension Bridge Trail", "Hiking", "Scenic walking path crossing the Kali Gandaki suspension bridge from Jomsom through apple orchards to Dhumba Lake.", "Autumn, Spring", 28.7710, 83.7150, "1-1.5 hours", 1.25),
        ],
        "DEST101": [
            ("Kalopani & Lete Dhaulagiri-Annapurna Viewpoint", "Viewpoint", "Breathtaking lower Mustang valley floor framed by 8,167 m Dhaulagiri I and 8,091 m Annapurna I across the deepest gorge.", "Autumn, Spring", 28.6410, 83.6010, "1-1.5 hours", 1.25),
            ("Titi Lake Pine Forest Wetland", "Nature", "High-altitude turquoise lake set in dense pine woodland above Kalopani, renowned for Himalayan waterfowl and Dhaulagiri reflections.", "Autumn, Spring", 28.6510, 83.6150, "1.5-2 hours", 1.5),
            ("Larjung & Naurikot Traditional Thakali Villages", "Cultural", "Wind-sheltered stone-alleyed Thakali villages in Thasang with whitewashed houses and dramatic mountain backdrops.", "Autumn, Spring", 28.6850, 83.6200, "1-1.5 hours", 1.25),
            ("Dhaulagiri Icefall Lower Approach Trail", "Hiking", "Alpine pasture and moraine trail climbing west from Larjung and Kalopani toward the towering Dhaulagiri Icefall.", "Autumn, Spring", 28.6720, 83.5950, "1.5-2 hours", 1.75),
        ],
        "DEST102": [
            ("Lupra Yungdrung Phuntsok Ling Bon Monastery", "Religious", "Rare pre-Buddhist Bon monastery in the Panda Khola canyon preserving ancient Bonpo scriptures, masks, and murals.", "Autumn, Spring", 28.8050, 83.7920, "1-1.5 hours", 1.25),
            ("Lupra Traditional Mud-Brick Village & Orchards", "Cultural", "Secluded oasis of green apple and walnut trees contrasting against Mustang's dramatic eroded canyon cliffs.", "Autumn, Spring", 28.8040, 83.7905, "1-1.5 hours", 1.25),
            ("Panda Khola Canyon Trail", "Hiking", "Winding canyon footpath connecting Lupra with the Kali Gandaki valley between Jomsom and Kagbeni.", "Autumn, Spring", 28.7980, 83.7720, "1.5-2 hours", 1.5),
            ("Lupra Pass (Pakling) Viewpoint", "Viewpoint", "High windswept pass between Muktinath/Jharkot and Lupra offering sweeping views of Dhaulagiri and Nilgiri.", "Autumn, Spring", 28.8110, 83.8080, "1-1.5 hours", 1.25),
        ],
        "DEST103": [
            ("Shija Jhong Five-Storey Cliff Sky Caves", "Heritage", "Prehistoric 2,500-year-old multi-level cave complex carved high into vertical ochre sandstone cliffs at Chhoser.", "Autumn, Spring", 29.2280, 83.9720, "1.5-2 hours", 1.5),
            ("Garphu & Nyiphuk Cave Monasteries", "Religious", "Active Buddhist monasteries built directly into the red rock cliffs of the Chhoser valley north of Lo Manthang.", "Autumn, Spring", 29.2310, 83.9700, "1-1.5 hours", 1.25),
            ("Namgyal Gompa & Tingkhar Summer Palace", "Cultural", "Hilltop monastery and the former King of Lo's summer palace complex west of the Chhoser valley.", "Autumn, Spring", 29.2050, 83.9450, "1-1.5 hours", 1.25),
            ("Kora La Trans-Himalayan Plateau Viewpoint", "Viewpoint", "Wide high-altitude Tibetan plateau border pass (4,660 m) north of Chhoser with vast desert-mountain horizons.", "Autumn, Spring", 29.2850, 83.9780, "1.5-2 hours", 1.5),
        ],
        "DEST104": [
            ("Pashupatinagar Border Market & Tea Slopes", "Cultural", "Bustling eastern Nepal-Darjeeling border market town surrounded by mist-wrapped tea hills and cardamom groves.", "Year-round", 26.9350, 88.1250, "1-1.5 hours", 1.25),
            ("Himalayan Yak & Cow Cheese Factory Visit", "Cultural", "Artisanal high-hill dairy and chhurpi production center in the Pashupatinagar-Suryodaya hills.", "Year-round", 26.9320, 88.1180, "1 hour", 1.0),
            ("Karfok Pine Forest & Panchakanya (Sano Pathibhara)", "Religious", "Tall cryptomeria pine woodland and hilltop goddess temple climbed by 1,040 stone steps along the Suryodaya ridge.", "Year-round", 26.8850, 88.0550, "1.5-2 hours", 1.5),
            ("Gorkhey & Samalbung Tea Valley Trail", "Hiking", "Picturesque country walking route through emerald tea gardens and Lepcha-Rai homesteads between Antu and Pashupatinagar.", "Autumn, Spring", 26.9480, 88.1050, "1-1.5 hours", 1.25),
        ],
        "DEST105": [
            ("Panitar Terraced Tea Garden Viewpoint", "Nature", "Rolling green amphitheater of manicured tea estates in Deumai Municipality, popular for photography and picnics.", "Year-round", 26.9300, 87.8100, "1.5-2 hours", 1.5),
            ("Todke Waterfall (Todke Jharana 280-ft Cascade)", "Nature", "One of eastern Nepal's tallest waterfalls plunging 85 meters down mossy forest cliffs in Mabu, northern Ilam.", "Year-round", 27.0450, 87.9450, "1.5-2 hours", 1.5),
            ("Mangalbare & Deumai River Heritage Walk", "Cultural", "Charming western Ilam hill market town and riverside trail leading toward Siddhithumka and Gajurmukhi.", "Year-round", 26.9380, 87.8020, "1-1.5 hours", 1.25),
            ("Bhaludhunga Ecotourism Pine Park", "Viewpoint", "Community-managed pine forest ridge and rocky viewpoint near Ilam Bazaar offering views down to the Terai plains.", "Year-round", 26.9020, 87.9120, "1-1.5 hours", 1.25),
        ],
    }

    # Assign sequential attraction IDs starting at A366 and flatten all destination specs into row dicts.
    rows = []
    next_idx = 366
    for dest_id, items in specs.items():
        for name, cat, desc, season, lat, lon, est_dur, dur_hrs in items:
            rows.append({
                "attraction_id": f"A{next_idx:03d}",
                "destination_id": dest_id,
                "attraction_name": name,
                "category": cat,
                "description": desc,
                "best_season": season,
                "latitude": lat,
                "longitude": lon,
                "estimated_visit_duration": est_dur,
                "visit_duration_hours": dur_hrs,
            })
            next_idx += 1
    return rows


# Generates guided excursion and trail photography activity records with NPR cost ranges for each new destination.
def _generate_new_activities() -> list[dict]:
    rows = []
    next_idx = 354
    # Create two activities per destination tailored to whether the destination is a trekking ridge or a heritage/nature site.
    for dest_id, dist_id, dest_name, dest_type, desc, lat, lon, rec_days in NEW_DESTINATIONS:
        is_trek = any(k in dest_type.lower() for k in ("trek", "base camp", "ridge", "peak", "alpine"))
        rows.append({
            "activity_id": f"ACT{next_idx:03d}",
            "destination_id": dest_id,
            "activity_name": f"Guided {dest_name} {'Trekking & Viewpoint Excursion' if is_trek else 'Heritage & Nature Tour'}",
            "category": "Trekking" if is_trek else "Sightseeing / Culture",
            "best_season": "Autumn, Spring",
            "estimated_cost_npr": "800-1500",
            "min_cost_npr": 800.0,
            "max_cost_npr": 1500.0,
            "avg_cost_npr": 1150.0,
        })
        next_idx += 1
        rows.append({
            "activity_id": f"ACT{next_idx:03d}",
            "destination_id": dest_id,
            "activity_name": f"{dest_name} Sunrise Photography & Trail Walk",
            "category": "Hiking / Photography",
            "best_season": "Year-round",
            "estimated_cost_npr": "200-500",
            "min_cost_npr": 200.0,
            "max_cost_npr": 500.0,
            "avg_cost_npr": 350.0,
        })
        next_idx += 1
    return rows


# Generates local community teahouse and cultural immersion experience rows for each expanded destination.
def _generate_new_experiences() -> list[dict]:
    rows = []
    next_idx = 226
    # Build one high-interaction cultural experience entry with cost and duration per new destination.
    for dest_id, dist_id, dest_name, dest_type, desc, lat, lon, rec_days in NEW_DESTINATIONS:
        rows.append({
            "experience_id": f"EXP{next_idx:03d}",
            "destination_id": dest_id,
            "experience_name": f"{dest_name} Community Teahouse & Cultural Immersion",
            "experience_type": "Cultural / Local Experience",
            "description": f"Connect with local hosts and guides in {dest_name} while exploring {desc[:120]}",
            "interaction_level": "High",
            "estimated_cost_npr": "400-800",
            "duration": "1.5-2 hours",
            "min_cost_npr": 400.0,
            "max_cost_npr": 800.0,
            "avg_cost_npr": 600.0,
            "duration_hours": 1.5,
        })
        next_idx += 1
    return rows


# Generates regional specialty food recommendations for every new destination based on its parent district.
def _generate_new_foods() -> list[dict]:
    # Define signature regional dishes and average NPR meal prices for each of the seven supported districts.
    district_food_templates = {
        "D001": ("Mountain Teahouse Dal Bhat & Gurung Dhindo", "Traditional Himalayan Set", "Hearty millet dhindo or dal bhat with gundruk soup and local greens served along Kaski mountain trails.", 450.0, "Lunch / Dinner", "Tea House / Homestay"),
        "D002": ("Traditional Newari Khaja & Spiced Chiya", "Newari Specialty", "Authentic beaten-rice platter with choila, bara, and spiced milk tea at local valley eateries.", 400.0, "Lunch / Snack", "Local Eatery"),
        "D003": ("Tharu Village Thali & Grilled Sekuwa", "Tharu Regional Cuisine", "Home-style Tharu rice platter with local river fish, dhikri, and charcoal-grilled sekuwa.", 450.0, "Lunch / Dinner", "Cultural Homestay"),
        "D004": ("Lalitpur Newari Samay Baji & Trout Set", "Newari / Hill Cuisine", "Ceremonial Newari platter and fresh hillside spring-water dishes from southern Lalitpur.", 450.0, "Lunch / Dinner", "Local Restaurant"),
        "D005": ("Bhaktapur Heritage Khaja Set & Juju Dhau", "Newari Culinary Heritage", "Traditional Bhaktapur platter followed by sweet clay-pot Juju Dhau (King Curd).", 350.0, "Lunch / Dessert", "Heritage Eatery"),
        "D006": ("Thakali Buckwheat Thali & Apple Cider", "Trans-Himalayan Thakali", "Authentic Mustang Thakali khana set tempered with jimbu, yak cheese, and local Marpha apple products.", 500.0, "Lunch / Dinner", "Mountain Lodge"),
        "D007": ("Eastern Hill Tongba, Chhurpi & Organic Ilam Tea", "Eastern Kirat / Tea Country", "Freshly brewed orthodox Ilam tea paired with warm millet tongba, chhurpi, and local hill snacks.", 350.0, "Snack / Dinner", "Tea House / Homestay"),
    }
    rows = []
    next_idx = 183
    # Pair each new destination with its district's regional cuisine template.
    for dest_id, dist_id, dest_name, dest_type, desc, lat, lon, rec_days in NEW_DESTINATIONS:
        f_name, f_type, f_desc, f_cost, m_type, e_type = district_food_templates[dist_id]
        rows.append({
            "food_id": f"FOOD{next_idx:03d}",
            "destination_id": dest_id,
            "destination_name": dest_name,
            "food_name": f"{f_name} ({dest_name})",
            "food_type": f_type,
            "description": f_desc,
            "average_cost_npr": f_cost,
            "meal_type": m_type,
            "experience_type": e_type,
        })
        next_idx += 1
    return rows


# Generates four seasonal weather, crowd-level, and trail condition rows (Autumn, Winter, Spring, Monsoon) per destination.
def _generate_new_seasonality() -> list[dict]:
    seasons = [
        ("Autumn (Sep-Nov)", "Clear skies, crisp mountain visibility, dry trails", "Peak", "Trekking, sightseeing, photography, cultural walks", "None significant"),
        ("Winter (Dec-Feb)", "Cool dry days, cold mornings at higher elevations", "Moderate", "Sightseeing, day hikes, cultural visits", "Warm layers required at higher altitudes"),
        ("Spring (Mar-May)", "Mild temperatures, blooming rhododendrons and wildflowers", "High", "Trekking, nature walks, birdwatching, photography", "Occasional afternoon pre-monsoon haze"),
        ("Monsoon (Jun-Aug)", "Lush green hills, afternoon rain showers", "Low", "Cultural visits, short nature walks between showers", "Trails can be wet and slippery"),
    ]
    rows = []
    next_idx = 248
    # Create all four seasonal guidance records for every newly added destination.
    for dest_id, dist_id, dest_name, dest_type, desc, lat, lon, rec_days in NEW_DESTINATIONS:
        for s_name, cond, level, acts, restr in seasons:
            rows.append({
                "seasonality_id": f"SEA{next_idx:03d}",
                "destination_id": dest_id,
                "destination_name": dest_name,
                "season": s_name,
                "conditions": cond,
                "tourism_level": level,
                "activities_available": acts,
                "major_restrictions": restr,
                "notes": f"Recommended travel window data for {dest_name}.",
            })
            next_idx += 1
    return rows


# Merges all expanded destinations, attractions, activities, experiences, food, and seasonality into the processed CSVs idempotently.
def expand_all():
    # Collect the set of new destination IDs so re-running this script replaces old copies instead of creating duplicates.
    new_dest_ids = {item[0] for item in NEW_DESTINATIONS}

    # Update destinations.csv by removing any previous rows for these IDs and appending the fresh destination records.
    dest_path = PROCESSED_DIR / "destinations.csv"
    dest_df = pd.read_csv(dest_path)
    dest_df = dest_df[~dest_df["destination_id"].astype(str).str.strip().isin(new_dest_ids)].copy()
    new_dest_df = pd.DataFrame(
        NEW_DESTINATIONS,
        columns=[
            "destination_id", "district_id", "destination_name", "destination_type",
            "description", "latitude", "longitude", "recommended_days",
        ],
    )
    dest_combined = pd.concat([dest_df, new_dest_df], ignore_index=True)
    dest_combined.to_csv(dest_path, index=False, encoding="utf-8")
    print(f"Updated destinations.csv: {len(dest_combined)} rows")

    # Update attractions.csv with the four curated attractions per expanded destination.
    att_path = PROCESSED_DIR / "attractions.csv"
    att_df = pd.read_csv(att_path)
    att_df = att_df[~att_df["destination_id"].astype(str).str.strip().isin(new_dest_ids)].copy()
    new_att_df = pd.DataFrame(_generate_new_attractions())
    att_combined = pd.concat([att_df, new_att_df], ignore_index=True)
    att_combined.to_csv(att_path, index=False, encoding="utf-8")
    print(f"Updated attractions.csv: {len(att_combined)} rows")

    # Update activities.csv with guided tours and photography walks for the expanded destinations.
    act_path = PROCESSED_DIR / "activities.csv"
    act_df = pd.read_csv(act_path)
    act_df = act_df[~act_df["destination_id"].astype(str).str.strip().isin(new_dest_ids)].copy()
    new_act_df = pd.DataFrame(_generate_new_activities())
    act_combined = pd.concat([act_df, new_act_df], ignore_index=True)
    act_combined.to_csv(act_path, index=False, encoding="utf-8")
    print(f"Updated activities.csv: {len(act_combined)} rows")

    # Update local_experiences.csv with community teahouse and cultural immersion records.
    exp_path = PROCESSED_DIR / "local_experiences.csv"
    exp_df = pd.read_csv(exp_path)
    exp_df = exp_df[~exp_df["destination_id"].astype(str).str.strip().isin(new_dest_ids)].copy()
    new_exp_df = pd.DataFrame(_generate_new_experiences())
    exp_combined = pd.concat([exp_df, new_exp_df], ignore_index=True)
    exp_combined.to_csv(exp_path, index=False, encoding="utf-8")
    print(f"Updated local_experiences.csv: {len(exp_combined)} rows")

    # Update food.csv with district-matched local dishes for the expanded destinations.
    food_path = PROCESSED_DIR / "food.csv"
    food_df = pd.read_csv(food_path)
    food_df = food_df[~food_df["destination_id"].astype(str).str.strip().isin(new_dest_ids)].copy()
    new_food_df = pd.DataFrame(_generate_new_foods())
    food_combined = pd.concat([food_df, new_food_df], ignore_index=True)
    food_combined.to_csv(food_path, index=False, encoding="utf-8")
    print(f"Updated food.csv: {len(food_combined)} rows")

    # Update seasonality.csv with four-season weather and restriction notes for each expanded destination.
    sea_path = PROCESSED_DIR / "seasonality.csv"
    sea_df = pd.read_csv(sea_path)
    sea_df = sea_df[~sea_df["destination_id"].astype(str).str.strip().isin(new_dest_ids)].copy()
    new_sea_df = pd.DataFrame(_generate_new_seasonality())
    sea_combined = pd.concat([sea_df, new_sea_df], ignore_index=True)
    sea_combined.to_csv(sea_path, index=False, encoding="utf-8")
    print(f"Updated seasonality.csv: {len(sea_combined)} rows")

    # Recompute attractions_features.csv so the recommendation ranker immediately indexes the newly added attractions.
    engineer = SmartTripFeatureEngineer(PROCESSED_DIR)
    attraction_df, _ = engineer.build_attraction_features(att_combined)
    attraction_df.to_csv(PROCESSED_DIR / "attractions_features.csv", index=False, encoding="utf-8")
    print(f"Updated attractions_features.csv: {len(attraction_df)} rows")


# Run the dataset expansion script when called directly from the command line.
if __name__ == "__main__":
    expand_all()
