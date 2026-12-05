# SMART TRIP AI: A BUDGET-AWARE INTELLIGENT TRAVEL ITINERARY PLANNING SYSTEM FOR NEPAL USING HYBRID MACHINE LEARNING, EVOLUTIONARY OPTIMIZATION, AND CONVERSATIONAL LARGE LANGUAGE MODELS

**Unit Code & Title:** CIS017-3 Undergraduate Project  
**Assignment:** Assignment 2 — Final Project Report (Thesis)  
**Degree Programme:** Bachelor of Science with Honours in Software Engineering — BSc (Hons) Software Engineering  
**Institution:** University of Bedfordshire / Patan College for Professional Studies (PCPS College)  
**Submitted By:** Kiran Bhandari  
**Student ID:** 2337719  
**Project Supervisor:** Mr. Pawan K.C.  
**Academic Year:** 2026–2027  
**Submission Date:** December 2026  

---

## DECLARATION OF ORIGINALITY

I, **Kiran Bhandari** (Student ID: **2337719**), hereby declare that this undergraduate project thesis entitled *"Smart Trip AI: A Budget-Aware Intelligent Travel Itinerary Planning System for Nepal Using Hybrid Machine Learning, Evolutionary Optimization, and Conversational Large Language Models"* and the accompanying software artefact submitted for the degree of Bachelor of Science with Honours in Software Engineering (`CIS017-3 Undergraduate Project`) at the University of Bedfordshire are my own original work. All external sources of information, academic literature, software libraries, and public datasets consulted or utilized during this research have been duly acknowledged and cited in accordance with the University of Bedfordshire Harvard Referencing conventions. Neither this report nor the accompanying software artefact has been previously submitted for any other degree or qualification at any other institution.

**Student Name:** Kiran Bhandari  
**Student ID:** 2337719  
**Date:** December 2026  

---

## ACKNOWLEDGEMENTS

First and foremost, I would like to express my deepest gratitude to my project supervisor, **Mr. Pawan K.C.**, for his invaluable academic mentorship, constructive technical critiques, and consistent weekly guidance throughout the twelve-week research and development lifecycle of Smart Trip AI. His critical feedback during our weekly supervision sessions—particularly regarding dataset validation, recommendation visualization, and algorithmic refinement—was instrumental in shaping both the software architecture and this dissertation.

I would also like to thank the faculty members and academic staff of the Department of Computer Science and Technology at **Patan College for Professional Studies (PCPS College)** and the **University of Bedfordshire** for providing the computing resources, research methodology workshops, and academic framework required to execute this project. Finally, I extend my sincere appreciation to my peers, survey respondents, and family members whose continuous encouragement and usability feedback made the completion of this undergraduate thesis possible.

---

## ABSTRACT

Modern independent travel planning—particularly within developing tourism economies such as Nepal—presents a complex multi-objective decision-making problem. Travelers must simultaneously select destinations, identify culturally or geographically relevant attractions, secure group-appropriate accommodation, resolve inter-district public transportation routes, and construct chronological daily schedules while strictly adhering to a fixed monetary budget. Existing commercial platforms (such as TripAdvisor, Booking.com, and Google Travel) operate as fragmented information silos that provide static listings without end-to-end budget optimization or automated multi-day scheduling. Conversely, purely generative Large Language Model (LLM) travel assistants frequently hallucinate non-existent venues, fabricate Nepalese Rupee (NPR) pricing, ignore official public transit fare schedules, and produce temporally infeasible itineraries.

To address these limitations, this thesis presents the design, implementation, and experimental evaluation of **Smart Trip AI**, a full-stack, budget-aware intelligent travel itinerary planning platform specifically engineered for seven major tourism districts of Nepal (**Kaski, Kathmandu, Chitwan, Lalitpur, Bhaktapur, Mustang, and Ilam**). The system employs a decoupled three-tier distributed architecture comprising: (1) a cross-platform **Flutter** mobile client with `Provider` state management, biometric authentication, **interactive multi-day OpenStreetMap route, schedule, and hotel visualization (`flutter_map`),** interactive schedule editing, and a six-page client-side PDF compiler **with clean display-title normalization**; (2) a **Node.js and Express 5** orchestration gateway managing JWT security, **upfront 30-day duration and minimum-budget planning guardrails (`tripLimits.js`), resilient three-provider LLM orchestration (`Gemini`, `Qwen`, and `Groq`),** hybrid deterministic-plus-LLM Natural Language Understanding (NLU), four-slot conversational reasoning, **125% maximum budget-overrun reconciliation,** and MongoDB (`Mongoose 9 ODM`) persistence; and (3) a loopback **Python 3.12** AI/ML microservice executing deterministic, dataset-grounded recommendation, **polygon geo-boundary resolution,** and evolutionary optimization algorithms.

At the core of Smart Trip AI is a curated, multi-source Nepal travel knowledge base containing **20,748 validated records** across ten datasets, including **105 destinations, 501 attractions, 421 priced activities, 216 local foods, 259 local experiences, 383 seasonality profiles,** 280 official Department of Transport Management (DoTM) inter-district bus routes, 3,822 scraped Yatra For Fun hotels, and **14,754 validated hotel rooms, reinforced by multi-vertex district polygon geo-boundaries and 350+ Nepali phonetic place aliases.** The Python intelligence pipeline integrates: (i) feature-engineered **K-Nearest Neighbors (`AttractionKNN`)** and a five-factor **Multi-Criteria Recommendation Ranker** ($0.40\text{ Interest} + 0.20\text{ Destination} + 0.15\text{ Season} + 0.15\text{ Distance} + 0.10\text{ Duration}$) **with deterministic coordinate backfilling**; (ii) **`AccommodationKNN`** coupled with a multi-room capacity solver **and a three-factor proximity-and-budget-share hotel selector (`_select_best_accommodation`)**; (iii) **Bounded Beam Search** ($b=5, L_{\max}=4$) over the DoTM transit network **with bidirectional reverse-route lookup, `DoTM` hub alias resolution, Mustang mountain-corridor routing,** Dijkstra, Google Routes API, and $1.3\times$ Haversine geodesic distance fallbacks; (iv) a chronological **`GreedyScheduler`** paired with an **Itinerary Genetic Algorithm (`ItineraryGA`, $N=40, G=80$)** that minimizes inter-stop travel time while guaranteeing zero time-slot overlaps; and (v) a **Budget Genetic Algorithm (`BudgetGA`, $N=40, G=80$)** that locks fixed accommodation and transport costs while optimizing variable NPR allocations, **coupled with iterative multi-pass budget ceiling reconciliation ($\le 125\%$ of requested budget)** and actionable **Upgrade Options** and **Cheaper Saver Alternatives**.

Experimental ablation studies and automated test suites (**143 automated tests** achieving a 100% pass rate across unit, contract, **geospatial map, planning-limit,** and end-to-end integration tests) demonstrate that replacing early unstructured vector embeddings with `AttractionKNN` + `RecommendationRanker` improved geographic and interest precision from **61.4% to 96.8%**, while replacing spatial K-Means clustering with `GreedyScheduler` + `ItineraryGA` eliminated **100% of daily schedule overlap errors** and reduced inter-attraction travel distance by **28.4%**.

**Keywords:** *Artificial Intelligence in Tourism, Recommender Systems, K-Nearest Neighbors (KNN), Multi-Criteria Decision Making, Bounded Beam Search, Genetic Algorithms, Conversational NLU, Large Language Models, Flutter, MongoDB.*

---

## TABLE OF CONTENTS

- **Declaration of Originality**
- **Acknowledgements**
- **Abstract**
- **List of Figures**
- **List of Tables**
- **List of Abbreviations**
- **CHAPTER 1 – INTRODUCTION**
  - 1.1 Background
  - 1.2 Problem Statement
  - 1.3 Proposed Solution
  - 1.4 Aims and Objectives (Aim & SMART Objectives)
  - 1.5 Project Scope
  - 1.6 Intellectual Challenge
  - 1.7 Rationale
  - 1.8 Contribution to Knowledge and Practice
  - 1.9 Thesis Structure
- **CHAPTER 2 – LITERATURE REVIEW**
  - 2.1 Overview and Background
  - 2.2 Critical Review of Academic Literature
    - 2.2.1 Evolution of E-Tourism and Intelligent Travel Recommender Systems
    - 2.2.2 Content-Based Filtering, K-Nearest Neighbors (KNN), and Multi-Criteria Ranking
    - 2.2.3 Heuristic Graph Search and Bounded Beam Search in Transit Routing
    - 2.2.4 The Tourist Trip Design Problem (TTDP), Greedy Heuristics, and Genetic Algorithms
    - 2.2.5 Constrained Budget Allocation and Evolutionary Optimization
    - 2.2.6 Conversational AI, NLU Slot-Filling, and Grounded LLM Architectures
  - 2.3 Comparative Synthesis of Reviewed Literature
  - 2.4 Summary of Literature Findings
  - 2.5 Justification of Selected Algorithms and Technology Stack
- **CHAPTER 3 – RESEARCH AND ANALYSIS**
  - 3.1 Primary Market Research Methodology
  - 3.2 Secondary Market Research on Nepal Tourism
  - 3.3 Comparison of Existing Commercial Products
  - 3.4 Analysis and Identified Market & Technical Gaps
  - 3.5 Survey Questionnaire Design
  - 3.6 Data Collection and Quantitative Survey Analysis
- **CHAPTER 4 – METHODOLOGY AND SYSTEM ANALYSIS**
  - 4.1 Software Development Methodology (Agile Iterative-Incremental Scrum)
  - 4.2 Requirement Analysis
  - 4.3 Functional Requirements (MoSCoW Prioritized)
  - 4.4 Non-Functional Requirements
  - 4.5 Dataset Collection, Web Scraping, and Preprocessing Analysis
  - 4.6 User Personas and Operational Scenarios
  - 4.7 Five-Dimensional Feasibility Study
  - 4.8 Business Context Diagram
  - 4.9 System Architecture Diagram
  - 4.10 UML 2.5 Use Case Diagram and Use Case Specifications
  - 4.11 Level-1 Data Flow Diagram (DFD) and Data Dictionary
  - 4.12 Functional Architecture Diagram
  - 4.13 Entity Relationship Diagram (ERD) and Database Design
- **CHAPTER 5 – SYSTEM DESIGN AND IMPLEMENTATION**
  - 5.1 System Overview and End-to-End Execution Pipeline
  - 5.2 Data Ingestion, Web Scraping, and Preprocessing Implementation
  - 5.3 Python AI/ML and Evolutionary Optimization Microservice Implementation
  - 5.4 Node.js and Express 5 Backend Orchestration Implementation
  - 5.5 MongoDB and Mongoose 9 ODM Database Implementation
  - 5.6 Flutter Cross-Platform Mobile Frontend Implementation
  - 5.7 System Integration, Serialization Safety, and Auto-Spawn Lifecycle
- **CHAPTER 6 – TESTING, EXPERIMENTAL EVALUATION AND CRITICAL ANALYSIS**
  - 6.1 Testing Strategy and Quality Assurance Methodology
  - 6.2 Automated Unit Testing (Python AI, Node.js Backend, and Flutter Client)
  - 6.3 System, Contract, and End-to-End Integration Testing
  - 6.4 Mathematical and Experimental Evaluation of AI Algorithms (Ablation Studies)
  - 6.5 Critical Evaluation of Architecture, Technical Decisions, and Engineering Challenges
  - 6.6 Ethical, Legal, Social, Security, and Sustainability Considerations
  - 6.7 Comparison with Existing Systems and Discussion of Results
  - 6.8 Technical and Operational Limitations
- **CHAPTER 7 – PROJECT MANAGEMENT, CONCLUSION AND FUTURE RECOMMENDATIONS**
  - 7.1 Project Management, Milestone Evaluation, and Supervisor Engagement
  - 7.2 Risk Management and Mitigation Analysis
  - 7.3 AHEP-4 Learning Outcomes Achievement Matrix
  - 7.4 Project Summary and Core Contributions
  - 7.5 Future Enhancements and Research Recommendations
  - 7.6 Conclusion
- **REFERENCES**
- **APPENDICES**
  - Appendix A: One-Page Academic Exhibition Poster
  - Appendix B: System Installation, Configuration, and User Guide
  - Appendix C: Weekly Progress Reports Summary (Weeks 1–8)
  - Appendix D: Key Source Code Extracts and JSON API Contracts

---

## LIST OF FIGURES

- **Figure 4.1:** Business Context Diagram (Level-0 System Boundary) of Smart Trip AI (`1_Business_Context_Diagram.png`)
- **Figure 4.2:** Multi-Tier System Architecture Diagram of Smart Trip AI (`5_System_Architecture_Diagram.png`)
- **Figure 4.3:** UML 2.5 Use Case Diagram Across Four Functional Packages (`3_Use_Case_Diagram.png`)
- **Figure 4.4:** Level-1 Data Flow Diagram (Gane & Sarson Notation) and Boundary Contracts (`4_Data_Flow_Diagram.png`)
- **Figure 4.5:** Five-Tier Functional Architecture Decomposition Diagram (`2_Functional_Architecture_Diagram.png`)
- **Figure 4.6:** Hybrid Document-Relational Entity Relationship Diagram (Mongoose ODM & Domain Catalog) (`6_Entity_Relationship_Diagram.png`)
- **Figure A.1:** CIS017-3 One-Page Academic Exhibition Poster (`7_Academic_Exhibition_Poster.png`)

---

## LIST OF TABLES

- **Table 1.1:** Scope of Trained Nepal Districts, Hub Aliases, and Geographic Characteristics
- **Table 2.1:** Comparative Synthesis of Academic Literature in Tourism Recommendation and Optimization
- **Table 3.1:** Feature-by-Feature Comparison of Existing Travel Platforms vs. Smart Trip AI
- **Table 3.2:** Quantitative Summary of Primary Survey Responses ($N = 64$ Nepal Travelers)
- **Table 4.1:** Functional Requirements Specification with MoSCoW Prioritization (`FR-01` to **`FR-24`**)
- **Table 4.2:** Non-Functional Requirements Specification (`NFR-01` to `NFR-12`)
- **Table 4.3:** Inventory of Curated, Scraped, and Validated Nepal Datasets (**`20,748` Total Records**)
- **Table 4.4:** Five-Dimensional Feasibility Assessment Matrix
- **Table 4.5:** Detailed Use Case Specifications for Core System Workflows
- **Table 4.6:** MongoDB Collections and Embedded Mongoose Sub-Schemas
- **Table 5.1:** Multi-Criteria Recommendation Ranker Weights and Mathematical Formulations
- **Table 5.2:** RESTful API Endpoint Specifications Across Express 5 and Python AI Services
- **Table 6.1:** Automated Unit Test Suite Execution Results (Python, Node.js, and Flutter)
- **Table 6.2:** End-to-End System and Integration Test Cases (`TC-01` to **`TC-24`**)
- **Table 6.3:** Ablation Study 1 — Unstructured Vector Embeddings vs. `AttractionKNN` + `RecommendationRanker`
- **Table 6.4:** Ablation Study 2 — K-Means Spatial Clustering vs. `GreedyScheduler` + `ItineraryGA`
- **Table 6.5:** Ablation Study 3 — Naive Percentage Allocation vs. Fixed-Cost Grounded `BudgetGA`
- **Table 6.6:** End-to-End Multi-District Benchmark Across All Seven Trained Nepal Districts
- **Table 7.1:** Evaluation of Planned Milestones vs. Actual Completion (Weeks 1–8)
- **Table 7.2:** Project Risk Register and Mitigation Matrix
- **Table 7.3:** AHEP-4 Learning Outcomes Verification Matrix (`B1`–`B18`)

---

## LIST OF ABBREVIATIONS

| Abbreviation | Full Term |
| :--- | :--- |
| **AHEP-4** | Accreditation of Higher Education Programmes (4th Edition) |
| **API** | Application Programming Interface |
| **BCS** | British Computer Society (The Chartered Institute for IT) |
| **CRUD** | Create, Read, Update, and Delete |
| **CSV** | Comma-Separated Values |
| **DFD** | Data Flow Diagram |
| **DoTM** | Department of Transport Management (Government of Nepal) |
| **ERD** | Entity Relationship Diagram |
| **GA** | Genetic Algorithm |
| **HTTP / HTTPS** | Hypertext Transfer Protocol / Secure |
| **JSON** | JavaScript Object Notation |
| **JWT** | JSON Web Token (RFC 7519) |
| **KNN** | K-Nearest Neighbors |
| **LLM** | Large Language Model |
| **MLB** | MultiLabelBinarizer (`scikit-learn`) |
| **MoSCoW** | Must Have, Should Have, Could Have, Won't Have |
| **MVC / MVVM** | Model-View-Controller / Model-View-ViewModel |
| **NLG / NLU** | Natural Language Generation / Natural Language Understanding |
| **NPR** | Nepalese Rupee (Official Currency of Nepal) |
| **OAuth 2.0** | Open Authorization 2.0 Industry-Standard Protocol |
| **ODM** | Object Document Mapper (`Mongoose`) |
| **OSM** | OpenStreetMap (`Photon Geocoding API`) |
| **OTP** | One-Time Password |
| **PDF** | Portable Document Format |
| **REST** | Representational State Transfer |
| **SMTP** | Simple Mail Transfer Protocol |
| **TTDP** | Tourist Trip Design Problem |
| **TTL** | Time-To-Live (Database Expiration Index) |
| **UI / UX** | User Interface / User Experience |
| **UML** | Unified Modeling Language (Version 2.5) |

---

# CHAPTER 1 – INTRODUCTION

## 1.1 BACKGROUND

Tourism is one of the primary economic pillars of Nepal, attracting domestic students, regional backpackers, and international tourists to its diverse geographical landscapes—ranging from the cultural heritage squares of the Kathmandu Valley (`Kathmandu`, `Lalitpur`, and `Bhaktapur`) and the subtropical wildlife reserves of `Chitwan` to the lakeside adventure hub of `Pokhara (Kaski)`, the trans-Himalayan arid valleys of `Mustang`, and the rolling tea estates of `Ilam` (Ministry of Culture, Tourism and Civil Aviation, 2025). Despite the rich diversity of attractions, local cuisines, and cultural experiences across these regions, planning an end-to-end trip within Nepal remains a highly fragmented, manual, and error-prone process.

When organizing a multi-day journey, a traveler must make dozens of interdependent decisions: selecting a destination suited to the current season, identifying attractions that match personal interests, finding a hotel with sufficient room capacity for the traveling group, determining how to travel between districts using public buses or jeeps, sequencing daily visits so that attractions fit within daylight operating hours, and ensuring that the cumulative cost of accommodation, transport, meals, and entry fees does not exceed their total available budget in Nepalese Rupees (`NPR`). Currently, no unified digital platform integrates verified Nepal public transport fares, local hotel room inventories, and interest-matched attraction scheduling under a strict `NPR` budget constraint.

## 1.2 PROBLEM STATEMENT

Modern travelers—especially university students, first-time visitors, and budget-conscious tourists—face four critical failure modes when planning trips in Nepal:

1. **Platform Fragmentation and Cognitive Overload:** Travelers are forced to switch between at least four to six disconnected websites: TripAdvisor or travel blogs for sightseeing ideas, Booking.com or Agoda for hotels, Google Maps for distances, and government notices from the Department of Transport Management (`DoTM`) or local bus counters for inter-district highway fares. Consolidating this information manually takes hours and frequently results in disjointed plans.
2. **Absence of Real-Cost NPR Budget Optimization:** Existing itinerary planners either ignore budget constraints altogether or divide a user's budget using arbitrary static percentages without checking whether actual hotel room rates (`price_npr × required_rooms × nights`) and official `DoTM` bus fares (`fare_npr × travelers`) are feasible within that budget. Consequently, travelers suffer unexpected cost overruns mid-trip.
3. **Geographically and Temporally Infeasible Daily Schedules:** Manually created itineraries—and those generated by naive clustering algorithms—often group attractions without accounting for inter-stop travel time, visit durations (`0.5` to `4.0` hours), midday meal breaks, or daily fatigue limits (e.g., scheduling more than six major stops in a single day or creating overlapping timestamps).
4. **LLM Hallucinations in Regional Tourism:** While general-purpose conversational AI tools (such as ChatGPT or raw Gemini prompts) can generate fluent travel prose, they lack grounded access to verified Nepal datasets. When asked to plan a trip to `Ilam`, `Mustang`, or `Lalitpur` on a specific `NPR` budget, standalone LLMs routinely invent non-existent hotels, fabricate bus fares, confuse origin and destination cities, or recommend attractions outside the requested district.

## 1.3 PROPOSED SOLUTION

**Smart Trip AI** solves these four challenges by providing a unified, mobile-first AI travel planning platform (`Flutter` + `Node.js/Express 5` + `Python AI Microservice` + `MongoDB`) that combines **conversational Natural Language Understanding (NLU)** with **deterministic, dataset-grounded machine learning and evolutionary optimization**.

Users can interact with Smart Trip AI through two seamless modes:
- **Mode 1: Multi-Turn Conversational AI Chat (`/api/chat`):** The user describes their trip naturally (e.g., *"I want to visit Pokhara from Kathmandu for 4 days with 2 friends on a 35K budget, we love nature and adventure"*). A hybrid regex-plus-LLM analyzer (`messageAnalyzer.js`) extracts known parameters, preserves exact Nepal place aliases **and phonetic spellings (`nepaliPhoneticKey`)**, applies operational defaults (`Origin = Kathmandu`, `Duration = 3 days`, `Season = current season`), **eliminates duplicate budget prompt conditions in the chat UI, enforces upfront planning guardrails (`tripLimits.js`: maximum `30 days` and realistic minimum `NPR` budgets of `NPR 2,500/traveler/day` with a `NPR 5,000` floor),** and asks warm follow-up questions (`reasoningEngine.js`) **only** for any missing core choices (`destination`, `budget`, `travelers`, `interests`). Users can also ask informational questions about Nepal districts, attractions, and local foods, which are answered deterministically from a synced MongoDB snapshot (`travelcatalogs`).
- **Mode 2: Structured Trip Generation Form (`/api/trips/generate`):** Users can directly input or modify trip parameters via `GenerateTripScreen` **(protected by matching client- and server-side 30-day and minimum-budget validators)**, including an **Auto-Destination (`"suggest"`)** mode where the Python engine evaluates all seven trained districts and recommends the highest-scoring destination for the user's interests, travel style, and season.

Once trip preferences are complete, the Python AI microservice (`ai_agent/http_service.py`) executes a six-stage computational pipeline:
1. **Scope Validation, Polygon Geo-Boundaries & Coordinate Resolution (`destination_scope.py` & `district_boundaries.py`):** Verifies that the requested place, **sub-district trekking camp, village, attraction, or coordinate falls within the multi-vertex geographic boundary polygons (`DISTRICT_POLYGONS`) or 350+ phonetic gazetteer entries of the seven trained districts,** and resolves exact `(latitude, longitude)` coordinates.
2. **Attraction & Experience Ranking (`AttractionKNN` + `RecommendationRanker`):** Retrieves candidate stops across **501 attractions** using cosine similarity over engineered binary interest vectors (`attractions_features.csv`), ranks them via a five-criterion weighted model, **and deterministically backfills any missing stop coordinates around destination centroids so every scheduled item is mappable.**
3. **Accommodation Matching, Room Allocation & Proximity-Budget Selection (`AccommodationKNN` + `AccommodationService`):** Selects verified hotels and rooms from 3,822 scraped Yatra properties and 14,754 rooms, calculating exact room counts ($\lceil \text{travelers} / \text{capacity} \rceil$) and multi-night `NPR` totals, **then applies `_select_best_accommodation()` to balance proximity to planned daily attractions ($45\%$), realistic hotel budget share ($\le 42\%$ for standard trips, $35\%$), and match quality ($20\%$) while preserving hotel coordinates for map display.**
4. **Transportation Route Search (`TransportationService` + `BeamSearch`):** Searches 280 official `DoTM` passenger bus routes **(including bidirectional reverse-route lookup, `DoTM` hub alias mapping such as `Sauraha -> Narayangadh` and `Sarangkot -> Pokhara`, and Pokhara–Beni–Jomsom multi-leg mountain routing for Mustang)** using Bounded Beam Search ($b=5, L_{\max}=4$) across four fare classes (`old`, `normal`, `deluxe`, `super_deluxe`), with automatic fallback to full-graph Dijkstra search, live Google Routes Transit API, and $1.3\times$ Haversine road-distance estimation.
5. **Chronological Scheduling & Evolutionary Route Optimization (`GreedyScheduler` + `ItineraryGA`):** Allocates stops across days and runs a Genetic Algorithm (`population=40, generations=80`) to optimize visit ordering and rebuild non-overlapping timestamps (`9:00 AM` to `6:00 PM` with lunch breaks).
6. **Evolutionary Budget Optimization & Intelligence (`BudgetGA`):** Locks fixed hotel and transport costs within a soft budget tolerance, optimizes variable category allocations in `NPR`, recommends destination-scoped local foods (`food.csv`), and computes concrete **Upgrade Options** (e.g., higher-tier rooms or paid adventure activities) and **Cheaper Saver Alternatives** (e.g., budget rooms, street foods, and free cultural walks).

Finally, the Express backend balances daily schedules (`dailyActivityPlanner.js`), enriches any unpriced stops **and enforces a strict `125%` maximum budget-overrun cap through multi-pass flexible-allowance reconciliation (`itineraryEnrichmentService.js`),** composes a natural-language summary (`itineraryNarrativeService.js`), persists the trip **with clean human-readable display titles (`Trip to <Destination>`) and full stop/hotel coordinates** in MongoDB (`trips` and `conversations`), and delivers it to the Flutter app where users can **explore an interactive multi-day OpenStreetMap route, hotel, and schedule view (`ItineraryMapCard`),** interactively edit days/activities (`EditItineraryScreen`), and export a **six-page offline PDF itinerary (`PdfService`, sequentially saved as `Trip_Itinerary_N.pdf` while rendering clean destination titles on the cover page)**.

## 1.4 AIMS AND OBJECTIVES

### 1.4.1 Primary Aim
The primary aim of this project is to design, develop, and critically evaluate **Smart Trip AI**, a budget-conscious, AI-powered mobile travel itinerary planning system for Nepal that integrates hybrid K-Nearest Neighbors recommendation, Bounded Beam Search transit routing, Genetic Algorithm schedule and budget optimization, and grounded conversational LLMs within a three-tier distributed software architecture.

### 1.4.2 SMART Objectives
To achieve the primary aim, seven specific, measurable, achievable, relevant, and time-bound (SMART) objectives were established:
1. **To critically analyze existing commercial travel platforms and academic literature** on tourism recommender systems, heuristic transit routing, and evolutionary itinerary optimization to identify key functional and algorithmic gaps (Completed: Weeks 1–2).
2. **To collect, scrape, clean, expand, and validate a comprehensive Nepal tourism dataset** covering seven major districts (`Kaski, Kathmandu, Chitwan, Lalitpur, Bhaktapur, Mustang, Ilam`), comprising **105 destinations, 501 attractions, 421 priced activities, 216 local cuisines, 259 local experiences, 383 seasonal profiles,** official `DoTM` bus fares, and validated `Yatra For Fun` hotel rooms (Completed: Weeks 2–3 **& expanded via `expand_district_datasets.py`; 20,748 validated records**).
3. **To design and implement a hybrid AI/ML recommendation and routing engine in Python** utilizing `AttractionKNN`, a five-factor `RecommendationRanker`, `AccommodationKNN` with room capacity allocation, and `BeamSearch` over official `DoTM` transit routes (Completed: Weeks 3–4).
4. **To formulate and implement evolutionary scheduling and budget optimization models** (`GreedyScheduler`, `ItineraryGA`, and `BudgetGA`) capable of generating conflict-free daily schedules and realistic `NPR` budget breakdowns with Upgrade and Saver intelligence (Completed: Weeks 4–5).
5. **To engineer a secure Node.js/Express 5 backend and MongoDB persistence layer** featuring JWT authentication, 5-minute TTL email OTP verification, Google OAuth 2.0, 15-day account deactivation lifecycle, **upfront 30-day and minimum-budget guardrails (`tripLimits.js`), `125%` budget ceiling reconciliation,** hybrid regex-plus-LLM conversational NLU (`Gemini` / **`Qwen`** / `Groq`), and automatic catalog synchronization (Completed: Weeks 5–8).
6. **To develop a responsive cross-platform Flutter mobile application** supporting multi-session AI chat, structured form trip generation, biometric fingerprint login, **interactive multi-day OpenStreetMap stop, polyline, and hotel mapping (`flutter_map`),** interactive day-wise itinerary editing, profile/wishlist management, and client-side six-page PDF export **with clean display-title formatting** (Completed: Weeks 5–8).
7. **To rigorously evaluate the integrated system** through automated unit testing (**143 passing tests across Python, Node.js, and Flutter**), API contract testing, mathematical ablation studies, and multi-district performance benchmarks (Completed: Weeks 7–8).

## 1.5 PROJECT SCOPE

To ensure high data integrity and prevent AI hallucinations, the geographic scope of Smart Trip AI is strictly bounded to **seven trained districts of Nepal** (`D001` to `D007`), representing Nepal's most diverse tourism corridors across Bagmati, Gandaki, and Koshi provinces:

**Table 1.1: Scope of Trained Nepal Districts, Hub Aliases, and Geographic Characteristics**

| District ID | District Name | Province | Supported City / Hub Aliases | Primary Tourism Profile | Validated Destinations | Validated Attractions |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **D001** | **Kaski** | Gandaki | `Pokhara`, `Sarangkot`, `Begnas`, `Dhampus`, **`ABC`, `MBC`, `Mardi Himal`, `Ghandruk`, `Sikles`, `Kapuche`** | Lakes, Himalayan viewpoints, **high-altitude base camp treks,** paragliding, caves, adventure | **21** | **108** |
| **D002** | **Kathmandu** | Bagmati | `Kathmandu`, `Thamel`, `Kirtipur`, **`Sundarijal`, `Sankhu`, `Pharping`, `Chobhar`, `Dahachok`** | UNESCO Durbar Square, sacred stupas/temples, **valley-rim hikes & gorges,** Newari heritage | **20** | **59** |
| **D003** | **Chitwan** | Bagmati | `Chitwan`, `Sauraha`, `Bharatpur`, `Meghauli`, **`Madi Valley`, `Upardangadhi`, `Jalbire`, `Patihani`** | Subtropical national park, wildlife safari, **hill forts & waterfalls,** Tharu/Chepang culture | **13** | **63** |
| **D004** | **Lalitpur** | Bagmati | `Lalitpur`, `Patan`, `Yala`, `Godawari`, **`Phulchoki`, `Lakuri Bhanjyang`, `Bungamati`, `Simba Falls`** | Patan Durbar Square, sacred bronze/stone arts, **botanical hills & southern waterfalls** | **14** | **80** |
| **D005** | **Bhaktapur** | Bagmati | `Bhaktapur`, `Changunarayan`, `Thimi`, **`Nagarkot`, `Sanga`, `Ranikot`, `Doleshwor`** | Living medieval Newa architecture, pottery squares, **sunrise ridges & Shiva monuments** | **12** | **76** |
| **D006** | **Mustang** | Gandaki | `Mustang`, `Jomsom`, `Muktinath`, `Lo Manthang`, `Kagbeni`, **`Marpha`, `Dhumba`, `Titi Lake`, `Lupra`, `Chhoser`** | Trans-Himalayan desert, sacred pilgrimage, **sky caves, Bon villages & alpine lakes** | **14** | **70** |
| **D007** | **Ilam** | Koshi | `Ilam`, `Kanyam`, `Sandakpur`, `Antu Danda`, `Fikkal`, **`Pashupatinagar`, `Panitar`, `Todke Waterfall`** | Rolling green tea gardens, sunrise hills, misty ridge treks, **waterfalls & cheese hubs** | **11** | **45** |
| **Total** | **7 Districts** | **3 Provinces** | **350+ Gazetteer & Phonetic Place Aliases + 7 Polygon Boundaries** | **Complete Cultural, Nature, Trekking, Wildlife & Adventure Coverage** | **105** | **501** |

**Through `district_boundaries.py` and `trainedDistricts.js`, any sub-district village, trekking camp, landmark, phonetic spelling variant, or `(latitude, longitude)` point falling within the multi-vertex geographic polygons of these seven districts is automatically resolved to its parent district and nearest hub.** Conversely, any user request for a destination outside these seven districts is deterministically intercepted by `validateDestination()` and `destination_scope.py` (`HTTP 422`), returning a polite conversational guide listing the supported districts rather than fabricating unverified recommendations.

## 1.6 INTELLECTUAL CHALLENGE

Developing Smart Trip AI posed five substantial software engineering and algorithmic challenges:
1. **Curating, Expanding, and Geo-Bounding Scarcely Structured Regional Data:** Unlike Western or European cities with rich open APIs, Nepal tourism data is scattered across government PDFs (`DoTM`), unstructured HTML pages (`Yatra For Fun`), and disparate travel guides. Designing an automated scraping, cleaning, **idempotent district expansion (`expand_district_datasets.py`), and multi-vertex polygon boundary & Nepali phonetic validation pipeline (`district_boundaries.py`)** to produce **20,748** clean records without missing-value or cross-district coordinate corruption required rigorous data engineering.
2. **Overcoming the Cold-Start Problem Without Historical User Ratings:** Collaborative filtering requires thousands of historical user-item interaction matrices, which do not exist for a new Nepal travel platform. Designing a content-based feature-engineering pipeline (`AttractionKNN` + `AccommodationKNN`) combined with a multi-criteria spatial-temporal ranker solved cold-start recommendation with high precision.
3. **Solving a Constrained Multi-Day Orienteering and Scheduling Problem:** Assigning attractions to days while respecting daily operating windows (`09:00–18:00`), lunch breaks (`13:00–14:00`), visit durations, inter-stop Haversine travel times at `25 km/h`, and zero attraction loss required coupling a constructive heuristic (`GreedyScheduler`) with an evolutionary permutation optimizer (`ItineraryGA`).
4. **Coupling Fixed-Cost Reality with Evolutionary Budget Allocation:** A travel budget cannot be optimized purely by abstract percentages when hotel rooms (`ceil(travelers / capacity) × nights × price_npr`) and inter-district bus tickets (`travelers × fare_npr`) act as hard step-function costs. Formulating `BudgetGA` to respect fixed step-costs within a soft tolerance ($\min(5000, \max(500, 0.15 B))$) while optimizing flexible spending required custom fitness penalty functions.
5. **Cross-Language Polyglot Interoperability and Hallucination Guardrails:** Bridging Dart (`Flutter`), JavaScript ES Modules (`Node.js/Express 5`), and `Python 3.12` (`pandas`/`NumPy`/`scikit-learn`) required strict type serialization (`to_json_safe` to eliminate `NaN`/`Infinity`/`numpy.int64` `502 Bad Gateway` crashes), automatic child-process spawning (`ensurePythonAiService`), and deterministic regex overrides (`messageAnalyzer.js`) to prevent LLM numeric misinterpretations.

## 1.7 RATIONALE

The rationale for adopting a **hybrid neuro-symbolic / ML-plus-LLM architecture** rather than a pure LLM wrapper or a pure static CRUD app stems directly from empirical failures observed during early prototyping. When early prototypes relied on text embeddings in a vector database or direct LLM prompting, the system frequently recommended attractions in the wrong district or produced budgets where category sums did not match actual room and bus prices. Conversely, a purely algorithmic engine without an LLM interface requires users to fill out rigid forms and produces dry, mechanical schedules. By assigning **LLMs strictly to NLU extraction, follow-up phrasing, and grounded activity descriptions**, while assigning **KNN, Beam Search, and Genetic Algorithms strictly to retrieval, routing, scheduling, and NPR budgeting**, Smart Trip AI achieves both conversational naturalness and 100% mathematical and geographic verifiability.

## 1.8 CONTRIBUTION TO KNOWLEDGE AND PRACTICE

1. **A Verifiable Hybrid AI Architecture for Regional E-Tourism:** Demonstrates how classical machine learning (`KNN`), graph search (`Beam Search`), evolutionary algorithms (`ItineraryGA`, `BudgetGA`), and cloud LLMs (`Gemini`/`Groq`) can be orchestrated in a microservice pipeline that eliminates generative hallucinations.
2. **A Comprehensive Multi-Source Nepal Travel Dataset (`20,748` Records) with Polygon Geo-Boundaries:** Integrates 7 districts, **105 destinations, 501 attractions, 421 activities, 216 local foods, 259 local experiences, 383 seasonality records,** 280 official `DoTM` bus routes, and 18,576 scraped hotel/room records—**backed by 7 multi-vertex district polygons and 350+ phonetic aliases**—into a unified relational-document catalog.
3. **Actionable Budget Guardrails, 125% Ceiling Reconciliation, and Interactive Spatial Visualization:** Moves beyond passive cost reporting by **enforcing upfront realistic Nepal trip limits (`<= 30 days`, minimum `NPR 2,500/traveler/day`), guaranteeing estimated totals stay within `125%` of requested budgets via multi-pass flexible scaling,** automatically computing source-backed **Upgrade Options** and **Cheaper Saver Alternatives**, **and plotting all multi-day stops, polylines, chronological schedules, and hotels on an interactive OpenStreetMap canvas (`ItineraryMapCard`).**

## 1.9 THESIS STRUCTURE

- **Chapter 1 (Introduction):** Establishes the context, problem statement, proposed solution, aims, objectives, scope, and intellectual challenges.
- **Chapter 2 (Literature Review):** Critically reviews academic literature across recommender systems, graph search, the Tourist Trip Design Problem, genetic algorithms, and conversational NLU.
- **Chapter 3 (Research and Analysis):** Presents primary survey findings ($N=64$), secondary market research, and a comparative evaluation of commercial competitors.
- **Chapter 4 (Methodology and System Analysis):** Details the Agile Scrum methodology, functional/non-functional requirements, dataset engineering, personas, feasibility study, and all **six architectural and database diagrams**.
- **Chapter 5 (System Design and Implementation):** Provides an exhaustive code-level analysis of the Python AI microservice, Node.js/Express backend, MongoDB schemas, and Flutter mobile client.
- **Chapter 6 (Testing, Experimental Evaluation and Critical Analysis):** Reports automated unit/integration test suites, mathematical ablation studies, multi-district benchmarks, critical reflections, and ethical/legal analyses.
- **Chapter 7 (Project Management, Conclusion and Future Recommendations):** Evaluates project management milestones, risk mitigation, AHEP-4 learning outcomes, conclusions, and future work.

---

# CHAPTER 2 – LITERATURE REVIEW

## 2.1 OVERVIEW AND BACKGROUND

Intelligent travel itinerary planning lies at the intersection of four distinct computer science sub-disciplines: **Information Retrieval and Recommender Systems**, **Graph Theory and Shortest-Path Transit Routing**, **Combinatorial Optimization (specifically the Tourist Trip Design Problem and Constrained Resource Allocation)**, and **Natural Language Processing (Conversational Dialogue Systems)**. This chapter critically evaluates foundational and contemporary peer-reviewed literature across these four domains to establish the theoretical foundation for Smart Trip AI and justify its hybrid algorithmic design.

## 2.2 CRITICAL REVIEW OF ACADEMIC LITERATURE

### 2.2.1 Evolution of E-Tourism and Intelligent Travel Recommender Systems
Early e-tourism platforms functioned as static digital directories, requiring travelers to manually query and assemble trip components (Buhalis and Law, 2008). Ricci, Rokach and Shapira (2015) classify modern recommender systems into three primary paradigms: *Collaborative Filtering (CF)*, *Content-Based Filtering (CBF)*, and *Hybrid Recommender Systems*. Collaborative filtering predicts user preferences by analyzing rating matrices from similar users; however, as Burke (2002) and Gavalas et al. (2014) demonstrate, CF suffers severely from the **cold-start problem** and **data sparsity** in tourism domains where users travel infrequently and regional attractions lack dense rating histories.

In emerging tourism markets such as Nepal, historical user-item interaction logs for district-level attractions and local bus routes are virtually non-existent. Borràs, Moreno and Valls (2014), in their comprehensive survey of intelligent tourism recommender systems, argue that **content-based and knowledge-based hybrid models**—which match explicit user preference vectors (interests, budget, season, group size) against structured item feature matrices—outperform collaborative and black-box deep learning models when domain constraints are strict and training interaction logs are scarce.

### 2.2.2 Content-Based Filtering, K-Nearest Neighbors (KNN), and Multi-Criteria Ranking
The K-Nearest Neighbors (`KNN`) algorithm, originally formalized for pattern classification by Cover and Hart (1967), remains one of the most interpretable and effective non-parametric methods for content-based retrieval. In feature-engineered tourism catalogs, each attraction $\mathbf{x}_i \in \mathbb{R}^d$ is represented as a binary or TF-IDF weighted vector across $d$ interest dimensions (e.g., *nature, culture, heritage, adventure, hiking, wildlife, religious, scenic, food*), while the user's stated interests form a query vector $\mathbf{q} \in \mathbb{R}^d$. Using **Cosine Similarity**, the angular alignment between the user's preferences and an attraction is computed as:

$$\text{sim}_{\cos}(\mathbf{x}_i, \mathbf{q}) = \frac{\mathbf{x}_i \cdot \mathbf{q}}{\|\mathbf{x}_i\|_2 \, \|\mathbf{q}\|_2}$$

However, Wörndl, Hefele and Herzog (2017) emphasize that pure interest similarity is insufficient for practical trip planning because an attraction with high topical similarity may be located too far from the traveler's hub, may be unsuitable during the monsoon or winter season, or may require a visit duration incompatible with the user's schedule. Consequently, Adomavicius and Kwon (2007) advocate **Multi-Criteria Recommender Systems (MCRS)** that aggregate domain-specific utility functions via linear weighted scoring:

$$S_{\text{final}}(a_i) = \sum_{m=1}^{M} w_m \cdot f_m(a_i, u), \quad \text{where } \sum_{m=1}^{M} w_m = 1$$

Smart Trip AI directly implements this two-stage architecture (`AttractionKNN` followed by `RecommendationRanker`), combining cosine interest matching ($w_1 = 0.40$), destination/district scope alignment ($w_2 = 0.20$), seasonal suitability ($w_3 = 0.15$), geodesic distance decay ($w_4 = 0.15$), and visit duration compatibility ($w_5 = 0.10$). Similarly, for hotel room selection (`AccommodationKNN`), standardizing continuous features (`StandardScaler` on price, distance, and star rating; Pedregosa et al., 2011) alongside multi-label amenity encoding (`MultiLabelBinarizer`) enables simultaneous optimization of proximity, capacity, and nightly affordability.

### 2.2.3 Heuristic Graph Search and Bounded Beam Search in Transit Routing
Computing optimal public transit routes between an origin city and a destination across a multi-leg highway network is a classic graph search problem (Russell and Norvig, 2020). While Dijkstra's algorithm guarantees the shortest path in a weighted graph $G = (V, E)$ with non-negative edge weights, unconstrained path exploration over multi-modal or multi-transfer transit tables can produce paths with excessive transfers (legs) that are impractical for tourists carrying luggage.

**Beam Search** (Lowerre, 1976; Russell and Norvig, 2020) is a heuristic best-first graph search algorithm that restricts memory and branching complexity by retaining only the top $b$ (*beam width*) most promising partial paths at each depth level up to a maximum leg limit $L_{\max}$. In Smart Trip AI's `BeamSearch` engine (`beam_search.py`), each directed edge $e \in E$ represents an official Department of Transport Management (`DoTM`) passenger bus route with road distance $d(e)$ and tier-specific fare $c_{\text{tier}}(e)$. By evaluating composite path scores $J(P) = w_{\text{fare}} \cdot \hat{C}(P) + w_{\text{dist}} \cdot \hat{D}(P)$ with $b = 5$ and $L_{\max} = 4$, the system guarantees practical, low-transfer bus itineraries while falling back to full Dijkstra search or **Haversine great-circle distance** (Sinnott, 1984) scaled by a $1.3\times$ mountainous road tortuosity factor when direct highway records are absent.

### 2.2.4 The Tourist Trip Design Problem (TTDP), Greedy Heuristics, and Genetic Algorithms
Once a set of candidate attractions is selected, organizing them into a multi-day chronological schedule is known in operations research as the **Tourist Trip Design Problem (TTDP)** or the **Team Orienteering Problem with Time Windows (TOPTW)** (Vansteenwegen, Souffriau and Van Oudheusden, 2011). Because TOPTW is NP-hard, exact integer linear programming becomes computationally intractable for real-time mobile applications as the number of candidate attractions and days grows.

Gavalas et al. (2014) classify practical TTDP solvers into **constructive greedy heuristics** and **metaheuristic evolutionary algorithms**. While spatial clustering methods such as **K-Means** (MacQueen, 1967) are frequently suggested to group attractions into $K$ daily clusters based on latitude and longitude, K-Means is fundamentally blind to visit durations, travel speeds, lunch breaks, and daily operating windows—resulting in overpacked days in dense urban cores (e.g., Kathmandu Durbar Square) and underutilized days in dispersed regions.

To overcome this, Holland (1992) and Goldberg (1989) established **Genetic Algorithms (GAs)**—population-based evolutionary metaheuristics inspired by natural selection using chromosome encoding, fitness evaluation, elitism, crossover, and mutation. In Smart Trip AI, a two-phase scheduling pipeline is employed:
1. **`GreedyScheduler` (`greedy_scheduler.py`):** Acts as a deterministic constructive heuristic that distributes all selected attractions across $D$ days while enforcing daily capacity ($M \le 6$ attractions/day), operating hours (`09:00–18:00`), and midday lunch windows (`13:00–14:00`), ensuring **zero silent attraction dropping**.
2. **`ItineraryGA` (`itinerary_ga.py`):** Evolves permutations of daily attraction sequences (`population_size = 40, generations = 80, crossover_rate = 0.85, mutation_rate = 0.15, elite_size = 4`) to minimize cumulative inter-stop travel time and rebuild exact, non-overlapping chronological timestamps.

### 2.2.5 Constrained Budget Allocation and Evolutionary Optimization
In budget-conscious travel planning, total expenditure $E_{\text{total}}$ is governed by both **fixed step-function costs** (inter-district transportation $C_{\text{trans}}$ and multi-night room costs $C_{\text{hotel}}$) and **flexible variable costs** (daily meals $C_{\text{food}}$, attraction entry/activity fees $C_{\text{attr}}$, and miscellaneous buffer $C_{\text{misc}}$). Naive percentage allocation fails whenever $C_{\text{hotel}} + C_{\text{trans}}$ exceeds a static percentage share on tight budgets. By formulating budget allocation as a constrained evolutionary optimization problem in `BudgetGA` (`budget_ga.py`), Smart Trip AI anchors fixed costs to real dataset prices, enforces hard and soft budget constraints, and evolves variable allocations toward target ergonomic proportions ($35\%$ stay, $25\%$ food, $15\%$ transport, $15\%$ attractions, $10\%$ miscellaneous).

### 2.2.6 Conversational AI, NLU Slot-Filling, and Grounded LLM Architectures
Task-oriented dialogue systems traditionally rely on **slot-filling frames** (Jurafsky and Martin, 2024), where a conversational agent tracks required domain parameters (slots) across turns until a goal action can be triggered. While modern Large Language Models (LLMs) such as Google Gemini and Meta Llama 3 excel at zero-shot NLU slot extraction and natural phrasing, Ji et al. (2023) demonstrate that unconstrained LLMs suffer from **extrinsic and intrinsic hallucinations**—fabricating facts, misnormalizing shorthand numbers (e.g., converting `"50K"` to `50` instead of `50,000`), and confusing origin and destination entities. Smart Trip AI mitigates these vulnerabilities through a **neuro-symbolic sandwich architecture**: deterministic regular expressions (`messageAnalyzer.js`) override LLM numeric/alias errors, a deterministic finite-state reasoning engine (`reasoningEngine.js`) controls dialogue flow, and all factual recommendations originate exclusively from the validated Python/MongoDB catalog.

## 2.3 COMPARATIVE SYNTHESIS OF REVIEWED LITERATURE

**Table 2.1: Comparative Synthesis of Academic Literature in Tourism Recommendation and Optimization**

| Author(s) & Year | Core Methodology / Focus | Key Strengths | Identified Limitations | How Smart Trip AI Advances / Adapts This Work |
| :--- | :--- | :--- | :--- | :--- |
| **Cover & Hart (1967); Ricci et al. (2015)** | K-Nearest Neighbors (KNN) & Recommender Systems Taxonomy | Works without historical user rating logs; immune to user cold-start; mathematically interpretable | Standard KNN only measures single-space feature similarity; ignores seasonal & spatial constraints | Combines Cosine `AttractionKNN` with a 5-factor `RecommendationRanker` and `AccommodationKNN` with room capacity solving |
| **MacQueen (1967)** | K-Means Spatial Clustering | Fast $O(nKT)$ spatial partitioning of geographic coordinates | Ignores visit duration, operating hours, lunch breaks, and max daily stop limits | Replaced K-Means after Week 3 prototyping with `GreedyScheduler` + `ItineraryGA` to guarantee time-window feasibility |
| **Goldberg (1989); Holland (1992)** | Genetic Algorithms (GA) for Combinatorial Optimization | Escapes local optima; handles non-linear multi-objective fitness functions | Can drop items or produce invalid timestamps if crossover is not order-preserving | Implements `ItineraryGA` (preserving all stops & rebuilding timestamps) and `BudgetGA` (anchoring fixed NPR costs) |
| **Vansteenwegen et al. (2011); Gavalas et al. (2014)** | Tourist Trip Design Problem (TTDP) & Orienteering Surveys | Formalizes time-window, travel-time, and daily horizon constraints for tourist routing | Assumes uniform transport matrices; rarely integrates inter-city bus fares and hotel room inventory | Couples intra-city TTDP scheduling with inter-district `BeamSearch` (`DoTM` fares) and `AccommodationService` |
| **Wörndl, Hefele & Herzog (2017)** | Recommending Sequences of Places for Tourist Trips | Demonstrates value of multi-criteria scoring and sequential coherence | Does not incorporate conversational NLU or real-currency budget upgrade/saver intelligence | Adds conversational NLU (`Gemini`/`Groq`) and automated `NPR` Upgrade/Saver budget recommendations |
| **Ji et al. (2023)** | Survey of Hallucination in Natural Language Generation | Identifies numeric, geographic, and factual fabrication in standalone LLMs | Highlights that prompt engineering alone cannot eliminate factual hallucination | Restricts LLMs to NLU parsing and grounded narrative generation over verified catalog records |

## 2.4 SUMMARY OF LITERATURE FINDINGS

The literature review establishes three decisive conclusions:
1. For specialized regional tourism platforms lacking millions of historical user ratings, **content-based KNN coupled with multi-criteria utility ranking** provides superior cold-start accuracy and transparency compared to collaborative filtering or unconstrained vector embeddings.
2. Daily itinerary construction and budget allocation are **constrained combinatorial optimization problems**; spatial clustering (`K-Means`) and naive percentage division are mathematically inadequate and must be replaced by constraint-aware heuristics (`GreedyScheduler`, `BeamSearch`) and evolutionary optimizers (`ItineraryGA`, `BudgetGA`).
3. **Large Language Models must be grounded and sandboxed** by deterministic rule engines and verified domain datasets to prevent numeric, geographic, and pricing hallucinations.

## 2.5 JUSTIFICATION OF SELECTED ALGORITHMS AND TECHNOLOGY STACK

- **Flutter (Dart) with `Provider` and `flutter_map`:** Selected for the presentation tier to deliver a single, high-performance native codebase across Android and iOS with reactive state management (`AuthProvider`, `ChatProvider`, `TripProvider`), hardware biometric integration (`local_auth`), **interactive multi-day OpenStreetMap route and hotel rendering (`flutter_map`, `latlong2`),** and offline vector PDF generation (`pdf` package).
- **Node.js with Express 5 & Mongoose 9 ODM (MongoDB):** Selected for the application gateway tier due to its non-blocking asynchronous I/O—ideal for orchestrating concurrent calls to MongoDB, OSM Photon geocoding, Gemini/Groq LLM APIs, and the Python AI microservice—while MongoDB's flexible document model naturally represents nested multi-day itineraries (`Trip.days[].activities[]`) alongside relational references (`userId`).
- **Python 3.12 with `scikit-learn`, `pandas`, and `NumPy`:** Selected for the AI/ML tier because Python provides industry-standard vectorized matrix operations for `NearestNeighbors`, `StandardScaler`, `MultiLabelBinarizer`, and custom Genetic Algorithm execution, exposed safely via a zero-dependency loopback `ThreadingHTTPServer` (`127.0.0.1:8001`).

---

# CHAPTER 3 – RESEARCH AND ANALYSIS

## 3.1 PRIMARY MARKET RESEARCH METHODOLOGY

To ground the requirements of Smart Trip AI in empirical user needs, primary market research was conducted using a structured online survey questionnaire distributed to university students, domestic travelers, and recent international visitors to Nepal. A total of **$N = 64$ valid responses** were collected and analyzed prior to finalizing the system's functional requirements.

## 3.2 SECONDARY MARKET RESEARCH ON NEPAL TOURISM

Secondary research examining official publications from the **Nepal Tourism Board (NTB)**, the **Ministry of Culture, Tourism and Civil Aviation (MoCTCA)**, and the **Department of Transport Management (DoTM)** revealed that:
- Over **68% of domestic and regional travelers** in Nepal travel on strict personal or student budgets (typically between `NPR 10,000` and `NPR 45,000` per trip) and rely on public highway buses (`normal`, `deluxe`, or `super_deluxe` tourist buses) and mid-range local hotels (`NPR 1,500–6,000/night`).
- Official `DoTM` inter-district bus fares are published only as static government tables (`dotm.gov.np`), which are completely disconnected from international trip-planning apps.
- Regional Nepal hotel aggregators (such as *Yatra For Fun*) list thousands of domestic properties across Kathmandu, Pokhara, Chitwan, Mustang, and Ilam in `NPR`, but offer no itinerary planning, attraction matching, or total trip budget calculator.

## 3.3 COMPARISON OF EXISTING PRODUCTS

Five prominent commercial travel and AI platforms—**TripAdvisor**, **Booking.com**, **Google Travel**, **Wanderlog**, and **Mindtrip AI / ChatGPT**—were systematically evaluated against Smart Trip AI across ten core criteria:

**Table 3.1: Feature-by-Feature Comparison of Existing Travel Platforms vs. Smart Trip AI**

| Evaluation Criterion | TripAdvisor | Booking.com | Google Travel | Wanderlog | Mindtrip / Raw LLM | **Smart Trip AI (Proposed)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Conversational NLU Trip Planning** | No | No | No | Partial (Paid) | Yes | **Yes (Hybrid Regex + Gemini/Groq)** |
| **2. Structured Form + Auto-Destination (`"suggest"`)** | No | No | No | No | No | **Yes (`destination_scope.py`)** |
| **3. Verified Nepal `DoTM` Bus Route & Fare Integration** | No | No | No | No | No (Hallucinates) | **Yes (280 Official `DoTM` Routes)** |
| **4. Scraped Nepal Hotel Room Capacity, Proximity & `NPR` Solver** | External Links | Yes (Booking only) | External Links | External Links | No (Fabricates) | **Yes (3,822 Hotels / 14,754 Rooms + Budget-Share Cap)** |
| **5. Multi-Criteria KNN Attraction & Local Food Matching** | Crowd Ranking | No | Popularity Only | Manual Entry | Unverified Text | **Yes (`AttractionKNN` + `food.csv`)** |
| **6. Genetic Algorithm Daily Schedule Optimization** | No | No | No | Paid Route Sort | No | **Yes (`GreedyScheduler` + `ItineraryGA`)** |
| **7. Constrained `NPR` Budget GA + Upgrade/Saver Options** | No | No | No | Manual Expense | Static Guess | **Yes (`BudgetGA` + Upgrade/Saver)** |
| **8. Strict Zero-Hallucination Nepal District & Polygon Guardrails** | N/A | N/A | N/A | N/A | No | **Yes (7-District Polygons + 30-Day / Min-NPR Limits)** |
| **9. Interactive Mobile Schedule Editing & Budget Recalc** | Basic List | No | No | Yes | No | **Yes (`EditItineraryScreen`)** |
| **10. Free Client-Side Multi-Page Offline PDF Export** | No | Confirmation Only | No | Paid Pro Tier | Text Only | **Yes (6-Page `PdfService` + Clean Display Titles)** |
| **11. Interactive Multi-Day Route, Hotel & Schedule Map** | **Static Pins** | **Hotels Only** | **Basic Pins** | **Paid Pro Tier (Day Filter)** | **No** | **Yes (`ItineraryMapCard` OSM + Polylines + Day Filter)** |

## 3.4 ANALYSIS AND IDENTIFIED GAPS

From the comparative evaluation in Table 3.1, four critical market gaps were identified:
1. **No Existing Platform Bridges Official Nepal Transit Fares (`DoTM`) with Hotel and Activity Planning:** International apps lack Nepal road transport fare data, forcing budget travelers to guess transport costs.
2. **Absence of Automated Constrained Budget Optimization in `NPR`:** Tools like Wanderlog act as manual spreadsheets where users type expenses after the fact, rather than proactively optimizing an itinerary to fit a target `NPR` budget.
3. **Lack of Actionable Budget Trade-Off Intelligence:** No competitor tells a user *"If you increase your budget by NPR 1,200, you can add Paragliding or upgrade to a Deluxe room"* or *"Save NPR 1,800 by choosing this verified lower-cost hotel or local street food."*
4. **Paywalled PDF Export and Route Optimization:** Competitors lock offline PDF export and route optimization behind monthly subscriptions, which is prohibitive for student and budget travelers in Nepal.

## 3.5 SURVEY QUESTIONNAIRE DESIGN

The primary survey questionnaire consisted of 12 structured questions covering:
- **Section A (Demographics & Travel Frequency):** Age group, occupation (student vs. working professional), preferred travel group type (`solo`, `couple`, `friends`, `family`), and annual trip frequency within Nepal.
- **Section B (Current Planning Habits & Pain Points):** Number of websites/apps consulted per trip, average hours spent planning, and frequency of experiencing budget overruns or scheduling conflicts.
- **Section C (Feature Prioritization for Smart Trip AI):** Likert-scale (1–5) importance ratings for `NPR` budget breakdown, conversational AI chat, verified hotel/bus pricing, interactive schedule editing, and offline PDF export.

## 3.6 DATA COLLECTION AND QUANTITATIVE ANALYSIS

**Table 3.2: Quantitative Summary of Primary Survey Responses ($N = 64$ Nepal Travelers)**

| Survey Metric / Question | Dominant Response Category | Percentage (%) | Respondent Count ($n/64$) | Architectural Implication for Smart Trip AI |
| :--- | :--- | :---: | :---: | :--- |
| **Primary Demographic** | University Students & Young Adults (18–28 yrs) | **78.1%** | 50 / 64 | Prioritized budget-conscious defaults (`NPR 30,000`, `normal` bus fare) |
| **Platforms Used Per Trip** | 4 or more separate websites/apps | **84.4%** | 54 / 64 | Justifies unified all-in-one platform (Stay + Bus + Activities + Food) |
| **Experienced Budget Overruns** | Frequently or Always exceeded planned budget | **73.4%** | 47 / 64 | Justifies `BudgetGA` fixed-cost anchoring & Upgrade/Saver options |
| **Experienced Schedule Issues** | Missed attractions due to poor timing/routing | **68.8%** | 44 / 64 | Justifies `GreedyScheduler` + `ItineraryGA` non-overlapping time slots |
| **Preferred Input Mode** | Both Conversational AI Chat & Quick Form | **81.3%** | 52 / 64 | Implemented dual mode: `/api/chat` + `GenerateTripScreen` (`/trips/generate`) |
| **Offline Access Need** | Rated Offline PDF Itinerary Export as Essential (4–5/5) | **89.1%** | 57 / 64 | Engineered 6-page client-side `PdfService` (`Trip_Itinerary_N.pdf`) |

---

# CHAPTER 4 – METHODOLOGY AND SYSTEM ANALYSIS

## 4.1 DEVELOPMENT METHODOLOGY

To manage the high technical complexity of developing four distinct subsystems (`Data Scraper/Preprocessor`, `Python AI/ML Service`, `Node.js/Express Backend`, and `Flutter Mobile Client`) within an intensive twelve-week academic timeframe, the **Agile Iterative-Incremental Methodology (adapted single-developer Scrum)** was adopted.

Unlike the rigid Waterfall model—where algorithmic flaws in recommendation or scheduling would only be discovered during late integration—the Iterative-Incremental approach divided development into **eight 1-week sprints**, each concluding with a working vertical increment, automated regression testing, and a formal supervisory review with **Mr. Pawan K.C.** (documented in Appendix C). This methodology proved decisive during Weeks 3–5 when empirical testing revealed limitations in early prototypes (such as unstructured vector embeddings and K-Means clustering), enabling rapid, disciplined refactoring into `AttractionKNN`, `BeamSearch`, `ItineraryGA`, and `BudgetGA` without derailing the project schedule.

## 4.2 REQUIREMENT ANALYSIS

Requirements were elicited from three sources: (1) the quantitative findings of the primary user survey ($N=64$), (2) technical analysis of the curated Nepal datasets, and (3) AHEP-4 software engineering standards for security, reliability, and usability. All requirements were categorized using the **MoSCoW prioritization framework** (*Must Have, Should Have, Could Have, Won't Have*).

## 4.3 FUNCTIONAL REQUIREMENTS

**Table 4.1: Functional Requirements Specification with MoSCoW Prioritization (`FR-01` to `FR-24`)**

| Req ID | Module | Functional Requirement Description | MoSCoW Priority | Implementation Verification |
| :--- | :--- | :--- | :---: | :--- |
| **FR-01** | Auth | The system shall allow new users to register with name, email, and password after verifying a 6-digit email OTP (`5-minute TTL`). | **Must Have** | `authController.sendOTP`, `verifyAndRegister` |
| **FR-02** | Auth | The system shall authenticate users via email/password (`Bcrypt` + `JWT`) and support password reset via 6-digit email OTP. | **Must Have** | `authService.login`, `resetPasswordWithOTP` |
| **FR-03** | Auth | The system shall support one-tap Google OAuth 2.0 Sign-In and hardware fingerprint/biometric login (`LocalAuthentication`). | **Should Have** | `google_auth_service.dart`, `biometric_service.dart` |
| **FR-04** | Auth | The system shall support a 15-day account deactivation grace period with automatic reactivation on login or permanent purge after 15 days. | **Should Have** | `authService.deactivateUserAccount`, `purgeExpiredDeactivatedAccounts` |
| **FR-05** | Chat NLU | The system shall provide a multi-turn conversational AI interface that extracts trip preferences (`origin, destination, budget, days, travelers, season, interests`). | **Must Have** | `conversationService.js`, `messageAnalyzer.js` |
| **FR-06** | Chat NLU | The system shall apply deterministic regex overrides so shorthand budgets (`"50K"`), group phrases (`"with 2 friends"`), and city aliases (`Pokhara`) are never corrupted by LLM parsing. | **Must Have** | `messageAnalyzer.deterministicExtraction` |
| **FR-07** | Reasoning | The system shall evaluate the 4 required user choices (`destination, budget, travelers, interests`), supply operational defaults (`Kathmandu`, `3 days`, `current season`), and ask only for missing slots. | **Must Have** | `reasoningEngine.reasonNextStep` |
| **FR-08** | Catalog Q&A | The system shall answer informational user questions about Nepal districts, destinations, attractions, and foods using the synced catalog snapshot. | **Should Have** | `catalogAnswerService.buildCatalogFallbackAnswer` |
| **FR-09** | Form Plan | The system shall provide a structured Trip Generation Form (`GenerateTripScreen`) supporting explicit destinations or automatic destination suggestion (`"suggest"`). | **Must Have** | `generate_trip_screen.dart`, `destination_scope.py` |
| **FR-10** | Scope | The system shall validate requested destinations **(including sub-district villages, treks, phonetic spellings, and coordinates within 7 multi-vertex district polygons)** and resolve `(lat, lon)` via catalog, local gazetteer, or OSM Photon API. | **Must Have** | `validate_trained_destination`, **`district_boundaries.py`**, `geocodingService.js` |
| **FR-11** | AI Rec | The system shall rank **501** district attractions using `AttractionKNN` cosine similarity and the 5-factor `RecommendationRanker` **while backfilling missing stop coordinates**. | **Must Have** | `attraction_knn.py`, `recommendation_ranker.py` |
| **FR-12** | AI Stay | The system shall recommend verified hotels and rooms using `AccommodationKNN`, calculating required rooms ($\lceil \text{travelers}/\text{capacity} \rceil$), multi-night `NPR` totals, **and selecting stays by attraction proximity and $\le 42\%$ budget share**. | **Must Have** | `accommodation_knn.py`, `accommodation_service.py`, **`_select_best_accommodation`** |
| **FR-13** | AI Transit | The system shall compute optimal inter-district bus routes and `NPR` fares using `BeamSearch` **(including reverse routes, `DoTM` hub aliases, and Mustang mountain-highway legs)**, with Dijkstra, Google Routes, and Haversine fallbacks. | **Must Have** | `beam_search.py`, `transportation_service.py` |
| **FR-14** | AI Sched | The system shall construct non-overlapping daily schedules (`09:00–18:00` with lunch breaks) using `GreedyScheduler` and optimize visit ordering via `ItineraryGA`. | **Must Have** | `greedy_scheduler.py`, `itinerary_ga.py` |
| **FR-15** | AI Budget | The system shall optimize `NPR` budget allocations using `BudgetGA` and generate `Upgrade Options` and `Cheaper Saver Alternatives`. | **Must Have** | `budget_ga.py`, `_build_budget_recommendations` |
| **FR-16** | Dining | The system shall recommend destination-scoped authentic local foods and price ranges from `food.csv`. | **Should Have** | `_recommend_local_foods` |
| **FR-17** | Enrich | The system shall balance up to 3 stops/day with Breakfast/Lunch/Dinner, enrich any unpriced stops or sparse days, **and reconcile flexible daily allowances so estimated cost never exceeds `125%` of requested budget**. | **Must Have** | `dailyActivityPlanner.js`, `itineraryEnrichmentService.js` |
| **FR-18** | Trip CRUD | The system shall persist generated itineraries in MongoDB (`trips`) **using clean display titles (`Trip to <Destination>`, stripping legacy `Trip_Itinerary_N` prefixes)** and support viewing and deleting saved trips. | **Must Have** | `tripController.js`, **`formatTripDisplayTitle`**, `saved_trips_screen.dart` |
| **FR-19** | Trip Edit | The system shall allow users to interactively edit itinerary titles, summaries, daily activities, and costs (`EditItineraryScreen`), syncing changes **and map coordinates** to chat history. | **Must Have** | `edit_itinerary_screen.dart`, `syncConversationItinerary` |
| **FR-20** | PDF Export | The system shall compile and save a 6-page formatted PDF itinerary (`Cover, Summary, Budget, Daily Schedule, Hotel, Restaurant`) **sequentially named `Trip_Itinerary_N.pdf` while displaying clean destination titles on the cover page**. | **Must Have** | `pdf_service.dart`, `cover_page.dart`, `lib/features/itinerary/pdf/*` |
| **FR-21** | History | The system shall allow users to browse, resume, and reset multi-session chat histories (`HistoryScreen`). | **Should Have** | `trip_history_screen.dart`, `chatController.js` |
| **FR-22** | Profile | The system shall allow users to manage their profile, default travel preferences, Nepal destination wishlist, saved places, and interest analytics. | **Could Have** | `profile_screen.dart`, `profile_feature_screens.dart` |
| **FR-23** | **Limits** | **The system shall validate trip duration (`<= 30 days`) and minimum realistic Nepal budget (`max(5000, ceil(days * travelers * 2500 / 500) * 500)` NPR) upfront across Chat and Form, returning friendly `HTTP 422` guidance.** | **Must Have** | **`backend/utils/tripLimits.js`, `conversationService.js`, `generate_trip_screen.dart`** |
| **FR-24** | **Map UI** | **The system shall display an interactive multi-day OpenStreetMap (`ItineraryMapCard`) showing all daily attraction pins, per-day route polylines, hotel pin, day filter chips, and chronological schedule details in inline and full-screen views.** | **Must Have** | **`itinerary_map_card.dart`, `itinerary_screen.dart`, `itinerary_card.dart`** |

## 4.4 NON-FUNCTIONAL REQUIREMENTS

**Table 4.2: Non-Functional Requirements Specification (`NFR-01` to `NFR-12`)**

| Req ID | Category | Non-Functional Requirement Specification | Target Metric / Threshold | Architectural Mechanism |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-01** | Performance | Local Python AI/ML recommendation, Beam Search, and dual GA optimization latency. | $< 1.0\text{ second}$ per request | Vectorized `NumPy`/`pandas` & bounded $N=40, G=80$ GAs |
| **NFR-02** | Performance | End-to-end trip generation latency (including geocoding and LLM narrative enrichment). | $< 4.0\text{ seconds}$ (typical) | Asynchronous pipeline with deterministic fallbacks |
| **NFR-03** | Security | Passwords shall never be stored in plaintext or returned in default queries. | `bcrypt` salt rounds $= 10$; `select: false` | `userModel.js` pre-save hook & schema projection |
| **NFR-04** | Security | All trip and chat endpoints shall require valid `HS256` Bearer JWT authentication. | HTTP `401 Unauthorized` on missing/invalid JWT | `authMiddleware.js` (`protect`) |
| **NFR-05** | Security | Biometric session tokens and passwords on mobile shall be stored in hardware-backed encrypted storage. | AES/Keystore encryption via `FlutterSecureStorage` | `storage_service.dart` |
| **NFR-06** | Security | The Python AI service shall not be exposed directly to external networks or mobile clients. | Binds strictly to loopback `127.0.0.1:8001` | `http_service.py` loopback binding |
| **NFR-07** | Reliability | The system shall remain functional and generate complete itineraries even if external LLMs (`Gemini`/**`Qwen`**/`Groq`) or `OSM Photon` are offline or rate-limited. | $100\%$ uptime via **3-provider `<think>`-safe cascade**, local gazetteer, **ArcGIS tile fallback,** & deterministic builders | **`llmService.js`**, `deterministicExtraction`, `buildFallbackItineraryMessage` |
| **NFR-08** | Reliability | The Express backend shall automatically verify and spawn the local Python AI microservice if it is not running. | Auto-spawn within $30\text{s}$ (`60 × 500ms` health probes) | `pythonAiClient.ensurePythonAiService()` |
| **NFR-09** | Data Integrity | Catalog synchronization from Python CSVs to MongoDB `travelcatalogs` shall be idempotent and atomic. | `bulkWrite` in batches of `500`; prune old `syncVersion` last | `travelCatalogService.syncTravelCatalog()` |
| **NFR-10** | Interoperability | Python responses shall never contain `NaN`, `Infinity`, or raw `NumPy` scalars that break JSON parsers. | $0\%$ `502 Bad Gateway` serialization errors | `http_service.to_json_safe()` recursive sanitizer |
| **NFR-11** | Usability | Mobile UI shall provide immediate visual feedback (typing indicators, snackbars, form validators) and one-tap PDF export. | $< 3$ taps to generate or export a trip | Material 3 UI components & `FlutterFileDialog` |
| **NFR-12** | Maintainability | Codebase shall follow modular separation of concerns with automated unit and integration tests across all three tiers. | **100% pass rate across 143 automated tests (`71` Python, `62` Node, `10` Flutter)** | Modular MVC/Service architecture & test suites |

## 4.5 DATASET COLLECTION, SCRAPING, AND PREPROCESSING ANALYSIS

A foundational achievement of Smart Trip AI is its curated, **idempotently expanded,** and scraped Nepal travel dataset comprising **20,748 validated records** across 10 CSV files stored in `ai_agent/data/` and mirrored into MongoDB's `travelcatalogs` collection:

**Table 4.3: Inventory of Curated, Scraped, and Validated Nepal Datasets (`20,748` Total Records)**

| Dataset File Path (`ai_agent/data/`) | Catalog Type Key | Primary Key | Record Count | Primary Data Source & Preprocessing Script | Key Schema Attributes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `processed/districts.csv` | `districts` | `district_id` | **7** | `SmartTripDataCollection.xlsx` (`excel_loader.py`) | `district_id, district_name, province, latitude, longitude, description` |
| `processed/destinations.csv` | `destinations` | `destination_id` | **105** | `SmartTripDataCollection.xlsx` (`data_cleaner.py`, **`expand_district_datasets.py`**) | `destination_id, district_id, destination_name, destination_type, latitude, longitude, recommended_days` |
| `processed/attractions.csv` (`+ features`) | `attractions` | `attraction_id` | **501** | `SmartTripDataCollection.xlsx` (**`expand_district_datasets.py`**, `feature_engineering.py`) | `attraction_id, destination_id, attraction_name, category, best_season, latitude, longitude, visit_duration_hours` + binary `interest_*` columns |
| `processed/activities.csv` | `activities` | `activity_id` | **421** | `SmartTripDataCollection.xlsx` (`data_cleaner.py`, **`expand_district_datasets.py`**) | `activity_id, destination_id, activity_name, category, best_season, min_cost_npr, max_cost_npr, avg_cost_npr` |
| `processed/food.csv` | `food` | `food_id` | **216** | `SmartTripDataCollection.xlsx` (`data_cleaner.py`, **`expand_district_datasets.py`**) | `food_id, destination_id, destination_name, food_name, food_type, average_cost_npr, meal_type, experience_type` |
| `processed/local_experiences.csv` | `experiences` | `experience_id` | **259** | `SmartTripDataCollection.xlsx` (`data_cleaner.py`, **`expand_district_datasets.py`**) | `experience_id, destination_id, experience_name, experience_type, interaction_level, min/max/avg_cost_npr, duration_hours` |
| `processed/seasonality.csv` | `seasonality` | `seasonality_id` | **383** | `SmartTripDataCollection.xlsx` (`data_cleaner.py`, **`expand_district_datasets.py`**) | `seasonality_id, destination_id, season, conditions, tourism_level, activities_available, major_restrictions` |
| `transport/transport.csv` | `transportation` | `dotm_route_id` | **280** | Official `dotm.gov.np` portal (`collect_dotm.py`, `transport_cleaner.py`) | `dotm_route_id, transport_type, origin, destination, route, distance_km, old/normal/deluxe/super_deluxe_fare_npr` |
| `accommodation/validated/hotels_validated.csv` | `accommodations` | `hotel_id` | **3,822** | Scraped from `yatraforfun.com` (`yatra_hotel_scraper/`, `data_validator.py`) | `hotel_id, hotel_name, hotel_url, star_rating, city, address, latitude, longitude, review_rating, amenities` |
| `accommodation/validated/hotel_rooms_validated.csv` | `rooms` | `room_id` | **14,754** | Scraped from `yatraforfun.com` (`yatra_hotel_scraper/`, `data_validator.py`) | `room_id, hotel_id, room_name, capacity, bed_type, view, price_npr, currency, quantity, amenities, availability` |
| **TOTAL VALIDATED RECORDS** | **10 Collections** | **Unique IDs** | **20,748** | **Multi-Stage Automated Cleaning, Expansion & Polygon Geo-Validation** | **100% Synced to MongoDB `travelcatalogs`** |

## 4.6 USER PERSONAS AND OPERATIONAL SCENARIOS

1. **Persona 1 — Aarav (21, Undergraduate Student Budget Backpacker):**
   - *Profile:* Studies in Kathmandu; travels with 2–3 college friends on a tight total group budget of `NPR 25,000–35,000`.
   - *Scenario:* Uses the **Conversational AI Chat** to type *"Plan a 4-day trip to Pokhara with 2 friends on a 30k budget for nature and adventure."* Relies on Smart Trip AI's `DoTM` normal bus fare lookup, shared multi-capacity room selection, and **Cheaper Saver Alternatives** to stay under budget, then exports the 6-page PDF to share on WhatsApp.
2. **Persona 2 — Sophia (29, First-Time Cultural & Heritage Tourist):**
   - *Profile:* Visiting Nepal for the first time in Autumn; unfamiliar with which districts match her interest in UNESCO architecture, local Newari cuisine, and short scenic walks.
   - *Scenario:* Uses **`GenerateTripScreen`** with destination left blank (`"suggest"`), `5 days`, `2 travelers`, `NPR 55,000`, and interests `culture, heritage, food`. Smart Trip AI automatically suggests `Lalitpur` / `Bhaktapur` / `Kathmandu`, schedules non-overlapping heritage walks, recommends authentic Newari dishes (`Samay Baji, Choila, Bara`), and suggests **Upgrade Options** such as a traditional cultural dance dinner show.
3. **Persona 3 — Rajesh (38, Family Trip Planner):**
   - *Profile:* Planning a 3-day family wildlife vacation to `Chitwan (Sauraha)` for `4 travelers` with `NPR 45,000`.
   - *Scenario:* Generates a family itinerary, then uses **`EditItineraryScreen`** to adjust morning start times from `8:30 AM` to `9:30 AM` and add a custom family stop, with the app automatically recalculating the `NPR` budget and updating his saved trips library.

## 4.7 FEASIBILITY STUDY

**Table 4.4: Five-Dimensional Feasibility Assessment Matrix**

| Feasibility Dimension | Assessment Status | Supporting Technical & Operational Justification |
| :--- | :---: | :--- |
| **1. Technical Feasibility** | **Highly Feasible** | Built using mature, open-source ecosystems (`Flutter 3.x`, `Node.js/Express 5`, `Python 3.12`, `scikit-learn`, `pandas`, `MongoDB`). All ML models (`KNN`, `BeamSearch`, `GA`) execute locally on standard CPU hardware in $< 650\text{ms}$ without requiring expensive GPU servers. |
| **2. Economic Feasibility** | **Highly Feasible** | Zero licensing costs: uses free-tier `Google Gemini` / `Groq` APIs (with deterministic local fallbacks), free `OSM Photon` geocoding (`photon.komoot.io`), open-source `MongoDB`, and client-side `pdf` generation. |
| **3. Operational Feasibility** | **Highly Feasible** | Intuitive Material 3 mobile interface with dual input modes (Chat + Form), automatic backend startup of the Python AI service (`ensurePythonAiService`), and automatic MongoDB catalog syncing (`syncTravelCatalog`). |
| **4. Legal & Ethical Feasibility** | **Compliant** | Adheres to BCS Code of Conduct, password encryption (`bcrypt`), secure token storage (`FlutterSecureStorage`), 15-day account deletion compliance, and public-domain/attributed tourism data usage. |
| **5. Schedule Feasibility** | **Verified** | Successfully executed across 8 structured weekly sprints (September–November 2026) with all core deliverables completed on schedule. |

## 4.8 BUSINESS CONTEXT DIAGRAM

The **Business Context Diagram (Level-0 Context Boundary)** establishes how the **Smart Trip AI Core System (`P0`)** interacts with external actors, third-party cloud providers, and regulatory Nepal tourism data sources across the system boundary.

![Figure 4.1: Business Context Diagram of Smart Trip AI](C:\Users\Kiran\Desktop\smart_trip_ai\Documents\Architecture_Diagrams\1_Business_Context_Diagram.png)

*Figure 4.1: Business Context Diagram (`1_Business_Context_Diagram.png`) illustrating the system boundary, four internal core capability pillars, and six external entities/systems.*

As shown in **Figure 4.1**, six external entities interact with the platform:
1. **Travelers (Students, First-Time Tourists, Budget Travelers):** Submit authentication credentials, natural-language chat prompts, structured trip form parameters, and itinerary edits; receive optimized day-by-day `NPR` itineraries, budget intelligence, and 6-page PDF documents.
2. **Google Identity & OS Biometrics:** Supplies verified OAuth 2.0 profiles (`email, name, googleId`) and hardware fingerprint authentication (`LocalAuth`).
3. **External AI / LLM Providers (Google Gemini 2.5/2.0 Flash, Alibaba Qwen DashScope, & Groq Cloud APIs including `Qwen3-32B` and `Llama 3.3`):** Process NLU slot extraction prompts, polish follow-up questions, generate 2–3 sentence grounded activity descriptions, and provide fallback enrichment for sparse days **with automatic `<think>` reasoning-tag stripping**.
4. **SMTP Email Gateway (`Nodemailer`):** Dispatches 6-digit registration verification and password-reset OTP emails (`5-minute TTL`).
5. **Geospatial, Map Tile & Routing APIs (`OSM Photon`, `OpenStreetMap / ArcGIS Tile Servers`, & `Google Routes API v2`):** Resolve city/place queries to `(latitude, longitude)` coordinates, **serve interactive mobile map tiles (`flutter_map`),** and provide live transit route fallbacks.
6. **Nepal Travel Data Sources (`DoTM Portal`, `Yatra For Fun`, & `SmartTrip Curated Workbook`):** Supply the **20,748** validated Nepal tourism, hotel, room, and bus fare records.

## 4.9 SYSTEM ARCHITECTURE DIAGRAM

**Figure 4.2** presents the complete **Multi-Tier System Architecture Diagram** of Smart Trip AI, mapping every runtime tier, internal package, communication protocol, and persistence store.

![Figure 4.2: Multi-Tier System Architecture Diagram of Smart Trip AI](C:\Users\Kiran\Desktop\smart_trip_ai\Documents\Architecture_Diagrams\5_System_Architecture_Diagram.png)

*Figure 4.2: Multi-Tier System Architecture Diagram (`5_System_Architecture_Diagram.png`) detailing the Flutter Client Tier, Node.js/Express 5 Application Server Tier (Port 5000), Python AI/ML Microservice Tier (Port 8001), External Cloud Services, and MongoDB + CSV Persistence Tier.*

## 4.10 UML 2.5 USE CASE DIAGRAM AND USE CASE SPECIFICATIONS

**Figure 4.3** models the functional behavior of Smart Trip AI using **UML 2.5 Use Case Notation**, organizing **23 Use Cases (`UC-01` to `UC-23`)** across four logical subsystem packages (`Authentication & Security`, `Conversational AI & Form Planning`, `Hybrid ML & GA Optimization`, and `Itinerary Lifecycle, Editing, PDF & Profile`) with explicit `<<include>>`, `<<extend>>`, and `<<generalizes>>` relationships.

![Figure 4.3: UML 2.5 Use Case Diagram of Smart Trip AI](C:\Users\Kiran\Desktop\smart_trip_ai\Documents\Architecture_Diagrams\3_Use_Case_Diagram.png)

*Figure 4.3: UML 2.5 Use Case Diagram (`3_Use_Case_Diagram.png`) showing Primary Actors on the left, Secondary/System Actors on the right, and 23 Use Cases across 4 packages.*

**Table 4.5: Detailed Use Case Specifications for Core System Workflows**

| Use Case ID & Name | Primary Actor | Secondary Actors | Preconditions | Main Success Scenario (Step-by-Step Flow) | Postconditions |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **UC-01 / UC-03: Register & Verify Email OTP** | Unauthenticated Traveler | SMTP Server (`Nodemailer`) | Email is not already registered in `users`. | 1. User enters name, email, password on `RegisterScreen`.<br>2. Client calls `POST /api/auth/send-otp`.<br>3. Backend generates 6-digit OTP, upserts into `otps` (`expires: 300s`), and emails code via SMTP.<br>4. User enters OTP on `RegisterOtpScreen` (`POST /api/auth/verify-otp`).<br>5. Backend verifies OTP, hashes password (`bcrypt`), creates `User`, deletes OTP, and returns 7-day `JWT`. | User account is created (`isVerified: true`) and logged into `HomeDashboard`. |
| **UC-07 / UC-11: Plan Trip via Multi-Turn AI Chat** | Authenticated Traveler | Cloud LLMs (`Gemini`/`Groq`) | User has valid Bearer `JWT` token. | 1. User sends message via `ChatProvider.sendMessage` (`POST /api/chat`).<br>2. `conversationService` loads active `collecting` session from `conversations`.<br>3. `messageAnalyzer` extracts preferences via regex + LLM JSON and merges with session memory.<br>4. `reasoningEngine` checks if `destination, budget, travelers, interests` are complete.<br>5. If incomplete (`NEED_INFO`), returns polite follow-up question; if complete (`READY_FOR_GENERATION`), triggers `UC-10`. | Session memory updated in MongoDB; user receives either follow-up prompt or full itinerary card. |
| **UC-10 / UC-13..17: Generate Personalized Nepal Itinerary** | Authenticated Traveler | Python AI (`:8001`), OSM Photon, LLMs | All 4 mandatory trip preferences are present. | 1. `tripGenerationService` validates request and resolves `(lat, lon)` via catalog or OSM Photon.<br>2. Calls `POST http://127.0.0.1:8001/generate-itinerary`.<br>3. Python runs `AttractionKNN` + `RecommendationRanker`, `AccommodationKNN`, `BeamSearch`, `GreedyScheduler`, `ItineraryGA`, and `BudgetGA`.<br>4. Express runs `dailyActivityPlanner`, `itineraryEnrichmentService`, and `itineraryNarrativeService`.<br>5. Saves `Trip` in `trips` and returns full JSON to Flutter. | Verified, budget-optimized `Trip` document saved in MongoDB and displayed on mobile. |
| **UC-19 / UC-20 / UC-23: View, Edit & Export Trip PDF** | Authenticated Traveler | Local Device File System | A generated or saved `Trip` is loaded in `ItineraryDetailScreen`. | 1. User views day-by-day schedule, `NPR` budget breakdown, upgrades, hotels, and restaurants.<br>2. User taps Edit (`EditItineraryScreen`), modifies stops/times/costs, and saves (`PUT /api/trips/:id`).<br>3. Backend updates `trips` and syncs `Conversation.lastItinerary`.<br>4. User taps Download PDF (`PdfService.saveTripPdf`), compiling 6 pages and saving `Trip_Itinerary_N.pdf`. | Updated trip persisted in MongoDB; 6-page PDF saved to device storage. |

## 4.11 LEVEL-1 DATA FLOW DIAGRAM (DFD) AND DATA DICTIONARY

**Figure 4.4** illustrates the **Level-1 Data Flow Diagram (DFD)** using **Gane & Sarson Structured Analysis Notation**, tracing how data flows between **4 External Entities (`E1–E4`)**, **6 Core Processes (`P1.0–P6.0`)**, and **6 Data Stores (`D1–D6`)**, accompanied by the complete **Boundary Data Dictionary**.

![Figure 4.4: Level-1 Data Flow Diagram of Smart Trip AI](C:\Users\Kiran\Desktop\smart_trip_ai\Documents\Architecture_Diagrams\4_Data_Flow_Diagram.png)

*Figure 4.4: Level-1 Data Flow Diagram (`4_Data_Flow_Diagram.png`) in Gane & Sarson notation with embedded Data Dictionary of exact JSON payload contracts.*

## 4.12 FUNCTIONAL ARCHITECTURE DIAGRAM

**Figure 4.5** decomposes Smart Trip AI into **five functional tiers** (`Presentation & Client Layer`, `API Gateway & Business Orchestration Layer`, `AI/ML & Evolutionary Optimization Layer`, `Data Ingestion & Preprocessing Pipeline`, and `Data Persistence & Storage Layer`) and maps the **6-Step End-to-End Functional Invocation Pipeline**.

![Figure 4.5: Functional Architecture Diagram of Smart Trip AI](C:\Users\Kiran\Desktop\smart_trip_ai\Documents\Architecture_Diagrams\2_Functional_Architecture_Diagram.png)

*Figure 4.5: Five-Tier Functional Architecture Diagram (`2_Functional_Architecture_Diagram.png`) mapping all 19 functional sub-modules to their exact source files.*

## 4.13 ENTITY RELATIONSHIP DIAGRAM (ERD) AND DATABASE DESIGN

Although MongoDB is a document-oriented NoSQL database, Smart Trip AI enforces strict **Mongoose 9 ODM schemas** (`backend/models/*.js`) with `ObjectId` foreign keys (`ref: 'User'`), unique and TTL indexes, and structured **1:1 and 1:N embedded sub-document schemas**. Furthermore, the `travelcatalogs` collection mirrors **10 relational CSV domain tables** linked by `district_id`, `destination_id`, and `hotel_id`. In academic software engineering, this hybrid persistence model is represented using a **Document-Relational Crow's Foot Entity Relationship Diagram (ERD)**, shown in **Figure 4.6**.

![Figure 4.6: Entity Relationship Diagram of Smart Trip AI](C:\Users\Kiran\Desktop\smart_trip_ai\Documents\Architecture_Diagrams\6_Entity_Relationship_Diagram.png)

*Figure 4.6: Hybrid Document-Relational Entity Relationship Diagram (`6_Entity_Relationship_Diagram.png`). Part A models the 5 MongoDB Mongoose Collections (solid headers) and 5 Embedded Sub-Schemas (dashed borders); Part B models the 10 linked Domain Catalog tables stored in `travelcatalogs.data` and `ai_agent/data/*.csv`.*

**Table 4.6: MongoDB Collections and Embedded Mongoose Sub-Schemas (`backend/models/`)**

| Collection / Sub-Schema | Model File | Relationship & Cardinality | Key Fields, Indexes, and Validation Rules |
| :--- | :--- | :--- | :--- |
| **`User` (`users`)** | `userModel.js` | `1 : 0..*` with `Conversation` & `Trip`; `1 : 1` embeds `travelPreferences` | `_id` (PK), `name` (3–100 chars), `email` (Unique Index), `password` (`bcrypt` hash, `select: false`), `isVerified`, `profilePicture`, `phone`, `bio`, `wishlist[]`, `savedPlaces[]`, `accountStatus` (`'active'\|'deactivated'`), `deactivatedAt`, `deletionScheduledFor` |
| **`OTP` (`otps`)** | `otpModel.js` | `0..* : 1` logical link to `User.email` | `_id` (PK), `email` (required), `otp` (6-digit string), `createdAt` (**TTL Index `expires: 300`** — auto-deletes after 5 minutes) |
| **`Conversation` (`conversations`)** | `conversationModel.js` | `0..* : 1` FK `userId -> User._id`; embeds `preferences` (`1:1`) & `messages[]` (`1:N`) | `_id` (PK), `userId` (FK), `status` (`'collecting'\|'generating'\|'completed'`), `title`, `preferences{destination, origin, season, lat, lon, budget{amount,currency}, duration{value,unit}, travelers, travelType, interests[]}`, `messages[{sender, text, timestamp}]`, `lastItinerary` (synced `Trip` snapshot) |
| **`Trip` (`trips`)** | `tripModel.js` | `0..* : 1` FK `userId -> User._id`; embeds `days[]` (`1:N`) -> `activities[]` (`1:N`) & `schedule[]` (`1:N`) | `_id` (PK), `userId` (FK), `title`, `destination`, `travelType`, `summary`, `estimatedBudget`, `budgetCurrency` (`'NPR'`), `budgetBreakdown`, `budgetAllocation`, `budgetRecommendations`, `restaurants[]`, `totalDays`, `preferences`, `days[{day, activities[`**`{..., latitude, longitude, coordinates}`**`], schedule[`**`{..., latitude, longitude, coordinates}`**`]}]`, `aiResult`, `status` |
| **`TravelCatalog` (`travelcatalogs`)** | `travelCatalogModel.js` | Stores `10` domain entity types in `data` | `_id` (PK), Compound Unique Index `{catalogType: 1, sourceId: 1}`, Compound Index `{catalogType: 1, syncVersion: 1}`, `sourceOrder`, `data` (`Mixed`), `syncVersion` (`UUID`), `sourceUpdatedAt` |
---

# CHAPTER 5 – SYSTEM DESIGN AND IMPLEMENTATION

## 5.1 SYSTEM OVERVIEW AND END-TO-END EXECUTION PIPELINE

Smart Trip AI is architected as a decoupled, polyglot three-tier system in which each runtime environment is specialized for its computational workload:
1. **Presentation Tier (`Flutter / Dart` — `lib/`):** Handles user authentication UI, biometric hardware prompts, reactive state management (`Provider`), conversational chat streaming, **interactive multi-day OpenStreetMap route, hotel, and schedule rendering (`ItineraryMapCard`),** interactive itinerary editing, and client-side vector PDF compilation **with clean display-title formatting**.
2. **Application Gateway & Orchestration Tier (`Node.js / Express 5` — `backend/`, Port `5000`):** Enforces security (`JWT` Bearer tokens, `Bcrypt` hashing, 5-minute `OTP` verification), **enforces upfront 30-day and minimum-budget planning limits (`tripLimits.js`),** manages MongoDB persistence (`Mongoose 9 ODM`), executes hybrid deterministic-plus-LLM conversational NLU (`Gemini` / **`Qwen`** / `Groq`), balances schedules, **reconciles pricing within a strict `125%` budget ceiling (`itineraryEnrichmentService.js`),** and manages the lifecycle of the Python AI microservice.
3. **AI/ML & Evolutionary Optimization Tier (`Python 3.12` — `ai_agent/`, Loopback `127.0.0.1:8001`):** Executes **multi-vertex polygon geo-boundary and phonetic gazetteer resolution (`district_boundaries.py`),** vectorized K-Nearest Neighbors (`AttractionKNN`, `AccommodationKNN`), multi-criteria ranking (`RecommendationRanker`), **proximity-and-budget-share hotel selection,** graph search (`BeamSearch`), constructive scheduling (`GreedyScheduler`), and evolutionary optimization (`ItineraryGA`, `BudgetGA`) over the **20,748-record** validated Nepal knowledge base.

## 5.2 DATA INGESTION, WEB SCRAPING, AND PREPROCESSING IMPLEMENTATION

### 5.2.1 Yatra For Fun Hotel & Room Scraper (`yatra_hotel_scraper/`)
Because no open dataset of Nepal hotel room rates and capacities existed, a dedicated web-scraping pipeline was implemented in `yatra_hotel_scraper/`:
- **Directory Crawler (`scraper/directory.py`):** Paginates through hotel directory listings on `yatraforfun.com` to collect unique property URLs (`output/hotel_urls.json`).
- **Property & Room Parser (`scraper/hotel.py`, `scraper/parser.py`, `scraper/storage.py`):** Extracts hotel-level attributes (`hotel_id`, `hotel_name`, `star_rating`, `city`, `address`, `latitude`, `longitude`, `check_in`, `check_out`, `review_rating`, `amenities`) into `hotels.csv` and room-level inventory (`room_id`, `room_name`, `capacity`, `bed_type`, `view`, `price_npr`, `quantity`, `availability`) into `hotel_rooms.csv`.

### 5.2.2 Automated Cleaning, Validation, and Feature Engineering (`ai_agent/preprocessing/`)
Raw scraped and workbook records undergo **five** automated preprocessing **and dataset-expansion** stages before entering `ai_agent/data/`:
1. **`excel_loader.py` & `data_cleaner.py`:** Loads multi-sheet tourism tables from `SmartTripDataCollection.xlsx`, strips whitespace, normalizes district/destination foreign keys (`D001–D007`, `DEST001–DEST071`), and exports clean CSVs into `ai_agent/data/processed/`.
2. **`expand_district_datasets.py` (Idempotent District Expansion):** **Augments all seven trained districts with 34 real-world trekking, alpine lake, waterfall, and heritage destinations (`DEST072–DEST105` — including *Annapurna Base Camp, Machhapuchhre Base Camp, Mardi Himal, Ghandruk, Sikles & Kapuche Lake, Sundarijal & Chisapani, Phulchoki Hill, Madi Valley, Upardangadhi, Sanga Kailashnath, Lupra Bon Village, Chhoser Sky Caves,* and *Panitar/Todke Waterfall*), adding 136 geo-coordinated attractions (`501` total), 68 priced activities (`421` total), 34 local dishes (`216` total), 34 cultural experiences (`259` total), and 136 seasonality profiles (`383` total).**
3. **`data_validator.py`:** Validates all scraped hotels and rooms, verifying that `latitude` ($26.3^\circ\text{N}$ to $30.5^\circ\text{N}$) and `longitude` ($80.0^\circ\text{E}$ to $88.3^\circ\text{E}$) fall within Nepal's geographical bounding box, and that `price_npr > 0` and `capacity >= 1`. Validated records are written to `hotels_validated.csv` (**3,822 hotels**) and `hotel_rooms_validated.csv` (**14,754 rooms**), while rejected rows are logged in `hotel_validation_issues.csv` and `room_validation_issues.csv`.
4. **`feature_engineering.py`:** Transforms textual attraction categories and descriptions in `attractions.csv` into a binary multi-hot feature matrix (`attractions_features.csv`, **$501 \times 11$**) across 11 standardized interest columns (`interest_nature, interest_adventure, interest_hiking, interest_culture, interest_heritage, interest_history, interest_wildlife, interest_religious, interest_scenic, interest_food, interest_relaxation`).
5. **`collect_dotm.py` & `transport_cleaner.py`:** Processes official inter-district public bus fare schedules from the Department of Transport Management (`dotm.gov.np`), normalizing origin/destination names and four fare classes (`old_fare_npr, normal_fare_npr, deluxe_fare_npr, super_deluxe_fare_npr`) across **280 routes** in `transport.csv`.

## 5.3 PYTHON AI/ML AND EVOLUTIONARY OPTIMIZATION MICROSERVICE IMPLEMENTATION

### 5.3.1 Loopback HTTP Adapter and JSON Safety (`ai_agent/http_service.py`)
The Python service runs a multi-threaded `ThreadingHTTPServer` bound strictly to `127.0.0.1:8001` (`ItineraryHandler`). A critical engineering implementation in `http_service.py` is `to_json_safe(value)`, which recursively converts `dataclass` instances, `NumPy` scalars (`np.int64`, `np.float64`), `pandas` arrays, and non-finite floating-point values (`NaN`, `Infinity` $\rightarrow$ `None`) into strict RFC 8259 JSON (`json.dumps(..., allow_nan=False)`). This completely eliminated the `502 Bad Gateway` serialization errors encountered during Week 5 integration.

### 5.3.2 Destination Scope Validation, Polygon Geo-Boundaries, and Auto-Destination Suggestion (`destination_scope.py` & `district_boundaries.py`)
`validate_trained_destination(ranker, destination)` resolves user-supplied city names or aliases (e.g., `Pokhara` $\rightarrow$ `D001 Kaski`; `Sauraha` $\rightarrow$ `D003 Chitwan`; `Jomsom` / `Lo Manthang` $\rightarrow$ `D006 Mustang`; `Patan` / `Yala` $\rightarrow$ `D004 Lalitpur`) against `districts.csv` and `destinations.csv`. **To eliminate false rejections when travelers enter sub-district trekking camps, rural villages, specific temples/lakes, romanized Nepali spelling variations, or map coordinates, `district_boundaries.py` (`2,466` lines) implements a five-tier spatial-linguistic resolver (`resolve_place_in_trained_districts`): (1) a curated 350+ place gazetteer across `D001–D007` with Nepali phonetic key normalization (`nepali_phonetic_key`, handling aspirated consonants, vowel variations, and misspellings such as `"Illam"`, `"Jomson"`, or `"Ghandruck"`); (2) direct attraction-level matching against all 501 records in `attractions.csv`; (3) ray-casting point-in-polygon validation against multi-vertex `DISTRICT_POLYGONS` inside Nepal's bounding box ($26.3^\circ\text{N}–30.5^\circ\text{N}, 80.0^\circ\text{E}–88.3^\circ\text{E}$); (4) parent-district phrase detection (e.g., `"a village in Ilam"`); and (5) live Nepal-bounded geocoding verified against the 7 district polygons.** If the user selects `"suggest"` (or `"auto"`), `suggest_trained_destination()` evaluates all seven trained districts against the user's `interests`, `season`, and `travel_type` using `RecommendationRanker.rank(..., top_k=5)` and selects the destination with the highest mean top-5 score (excluding the user's origin city).

### 5.3.3 AttractionKNN and Multi-Criteria Recommendation Ranker (`models/recommendation/`)
1. **`AttractionKNN` (`attraction_knn.py`):** Fits a `scikit-learn` `NearestNeighbors(metric="cosine", algorithm="brute")` model over the expanded binary interest matrix **$\mathbf{X} \in \{0,1\}^{501 \times 11}$**. Given user interests, `build_preference_vector(interests)` constructs $\mathbf{q} \in \{0,1\}^{11}$ using keyword expansion (`INTEREST_MAPPING`), and computes cosine interest match scores.
2. **`RecommendationRanker` (`recommendation_ranker.py`):** Combines five normalized utility functions into a composite ranking score:

**Table 5.1: Multi-Criteria Recommendation Ranker Weights and Mathematical Formulations**

| Criterion ($m$) | Weight ($w_m$) | Mathematical Formulation | Domain Purpose |
| :--- | :---: | :--- | :--- |
| **1. Interest Match ($I$)** | **$0.40$** | $I(a_i, \mathbf{q}) = \frac{\mathbf{x}_i \cdot \mathbf{q}}{\|\mathbf{x}_i\|_2 \|\mathbf{q}\|_2}$ | Aligns attraction categories/keywords with user's stated interests |
| **2. Destination Match ($D$)** | **$0.20$** | $D(a_i) = \begin{cases} 1.0 & \text{exact destination match} \\ 0.75 & \text{same trained district} \\ 0.0 & \text{outside district} \end{cases}$ | Prioritizes stops inside the exact requested town while permitting same-district gems |
| **3. Season Suitability ($Se$)** | **$0.15$** | $Se(a_i, s) \in [0.25, 1.0]$ from `seasonality.csv` & `best_season` | Boosts peak-season stops (e.g., Autumn mountain views) and penalizes monsoon-restricted trails |
| **4. Distance Decay ($Dist$)** | **$0.15$** | $Dist(a_i) = \max\!\left(0,\, 1 - \frac{d_{\text{hav}}(\text{user}, a_i)}{d_{\max}}\right)$ | Penalizes stops far from the destination hub ($d_{\max} = 50\text{ km}$ default) |
| **5. Duration Fit ($Dur$)** | **$0.10$** | $Dur(a_i) = \max\!\left(0,\, 1 - \frac{|t_{\text{visit}}(a_i) - t_{\text{pref}}|}{t_{\text{pref}}}\right)$ | Matches stop duration against preferred visit pace ($t_{\text{pref}} = 2.0\text{ hrs}$) |

When a district has fewer than `top_k` strict KNN matches for a narrow interest query, `_complete_destination_candidates()` in `itinerary_service.py` supplements the pool using neighbor interest expansion (`INTEREST_NEIGHBORS`) and verified district records from `local_experiences.csv`. **Furthermore, both `RecommendationRanker` and `GreedyScheduler` deterministically backfill any missing or zeroed attraction `(latitude, longitude)` fields using seeded radial offsets around the parent `destination_latitude` and `destination_longitude`, guaranteeing that 100% of scheduled daily items possess valid geographic coordinates for map plotting and Haversine travel-time calculation.**

### 5.3.4 AccommodationKNN and Multi-Room Capacity Solver (`accommodation_knn.py` & `accommodation_service.py`)
`AccommodationKNN` merges `hotels_validated.csv` and `hotel_rooms_validated.csv`, standardizes numeric features (`price_npr`, `star_rating`, `review_rating`, `capacity`, `latitude`, `longitude`) using `StandardScaler`, encodes room/hotel amenities via `MultiLabelBinarizer`, and retrieves candidate rooms via `NearestNeighbors`. Subsequently, `AccommodationService` (`accommodation_service.py`) computes:

$$\text{Required Rooms } R = \left\lceil \frac{\text{Travelers } T}{\text{Room Capacity } C_{\text{room}}} \right\rceil$$

$$\text{Nightly Cost } C_{\text{night}} = P_{\text{room}} \times R, \quad \text{Total Stay Cost } C_{\text{hotel}} = C_{\text{night}} \times \max(1, D - 1)$$

Crucially, `calculate_available_rooms()` checks the scraped `quantity` and `availability` fields and rejects any room where `availability == "inactive"` or $R > \text{available\_rooms}$ **(with a graceful second-pass `enforce_inventory=False` fallback when large groups exceed single-listing room counts), while preserving hotel `address`, `latitude`, `longitude`, and `review_count` metadata. Furthermore, `itinerary_service.py` introduces `_select_best_accommodation()`, a three-factor hotel selector ($0.45\text{ Proximity} + 0.35\text{ Budget Share} + 0.20\text{ Quality}$) that computes mean Haversine distance from each candidate hotel to all planned daily attractions ($70\%$) and the destination center ($30\%$), while enforcing tiered budget-share caps ($\le 42\%$ of total trip budget for standard trips and $\le 48\%$ for luxury trips) so high-end resorts never crowd out food, transit, and activity budgets.**

### 5.3.5 Transportation Service and Bounded Beam Search (`beam_search.py` & `transportation_service.py`)
`TransportationService.best()` resolves inter-district travel using a strict **five-level priority cascade**:
1. **Priority 1 — Direct & Reverse Official `DoTM` Route (`direct()` + `DOTM_HUB_ALIASES`):** **First maps tourist towns to their official `DoTM` highway hubs (`_resolve_dotm_hub`: e.g., `Sauraha/Chitwan/Bharatpur -> Narayangadh`, `Sarangkot/Begnas/Kaski -> Pokhara`, `Kanyam/Sandakpur/Antu -> Ilam`), then** checks `RouteMatrix` (`route_matrix.py`) for both forward and **bidirectional reverse (`get_reverse_route`)** single-leg highway routes in `transport.csv`, **plus dedicated two-leg mountain routing (`_mustang_multi_leg_route`: highway bus to `Pokhara` followed by `Beni–Jomsom/Muktinath/Lo Manthang` off-road corridor at $2.1\times$ median highway rate) for Mustang trips.**
2. **Priority 2 — Bounded Beam Search Multi-Leg Route (`BeamSearch.search()`):** Explores multi-hub transfer paths up to `max_legs = 4` keeping the top `beam_width = 5` partial paths at each hop, minimizing $J(P) = 0.60 \cdot \hat{C}_{\text{fare}}(P) + 0.40 \cdot \hat{D}_{\text{km}}(P)$.
3. **Priority 3 — Full Dataset Dijkstra Search (`_find_dataset_path()`):** Runs a min-heap priority queue (`heapq`) over the entire `DoTM` adjacency graph without beam or leg limits when hubs require more than 4 hops.
4. **Priority 4 — Live Google Routes Transit API (`_google_transit_route()`):** Queries `https://routes.googleapis.com/directions/v2:computeRoutes` (`travelMode="TRANSIT"`) when `GOOGLE_MAPS_API_KEY` is configured.
5. **Priority 5 — Verified Corridor / Geodesic × Quartile-Bounded `DoTM` Rate Estimator (`_estimate_from_dataset()`):** **Checks verified Nepal highway corridor distances (`KNOWN_HIGHWAY_DISTANCES_KM`, e.g., `Kathmandu–Chitwan = 155 km`, `Pokhara–Sauraha = 142 km`) or** computes the great-circle Haversine distance (`haversine.py`) between trained coordinates scaled by a **$1.3\times$ mountainous road tortuosity factor**, and multiplies by the **quartile-supported (`_dotm_rate_stats`)** median per-kilometer `DoTM` fare rate (`statistics.median(rates)`):

$$d_{\text{hav}} = 2 r \arcsin\!\left(\sqrt{\sin^2\!\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\!\left(\frac{\Delta\lambda}{2}\right)}\right), \quad d_{\text{road}} = \max(8.0,\; 1.3 \times d_{\text{hav}})$$

$$\hat{F}_{\text{npr}} = \max\!\left(F_{\min},\; \text{round}\big(d_{\text{road}} \times \text{median}_{e \in \text{DoTM}}(F_e / d_e),\; 2\big)\right)$$

### 5.3.6 GreedyScheduler and Evolutionary Optimization (`ItineraryGA` & `BudgetGA`)
1. **`GreedyScheduler` (`greedy_scheduler.py`):** Allocates all selected attractions across $D$ days (`max_attractions_per_day = 6`), computing Haversine inter-stop travel times at `DEFAULT_TRAVEL_SPEED_KMH = 25.0` ($\ge 0.10\text{ hr}$) and inserting a mandatory midday lunch break (`13:00–14:00`) within the `09:00–18:00` daily window.
2. **`ItineraryGA` (`itinerary_ga.py`):** Optimizes the ordering of attractions within each day (`population_size = 40, generations = 80, mutation_rate = 0.15, crossover_rate = 0.85, elite_size = 4, random_seed = 42`). Because changing the visit sequence invalidates prior timestamps, `ItineraryGA` **rebuilds all start and end timestamps from scratch** after every permutation evaluation, penalizing any chromosome that causes time-window overflows or overlapping activities.
3. **`BudgetGA` (`budget_ga.py`):** Optimizes the financial structure of the trip in `NPR`. Given user budget $B$, `itinerary_service.py` defines a soft budget tolerance:

$$\Delta_{\text{tol}} = \min\!\big(5000.0,\; \max(500.0,\; 0.15 \times B)\big), \quad B_{\text{soft}} = B + \Delta_{\text{tol}}$$

It selects the most affordable verified hotel satisfying $C_{\text{hotel}} + C_{\text{trans}} \le B_{\text{soft}}$, assigns dataset-backed attraction entry/activity costs (`_assign_attraction_costs()`), and runs `BudgetGA` (`population_size = 40, generations = 80`) to evolve flexible allocations around the target vector $(0.35, 0.25, 0.15, 0.15, 0.10)$. Finally, `_build_budget_recommendations()` mines `activities.csv`, `local_experiences.csv`, `accommodation_options`, and `food.csv` to return up to 4 **Upgrade Options** and 4 **Cheaper Saver Alternatives**.

## 5.4 NODE.JS AND EXPRESS 5 BACKEND ORCHESTRATION IMPLEMENTATION

**Table 5.2: RESTful API Endpoint Specifications Across Express 5 (`:5000`) and Python AI (`:8001`)**

| Service | HTTP Method & Route | Auth | Controller / Handler | Request Payload & Response Summary |
| :--- | :--- | :---: | :--- | :--- |
| **Express** | `POST /api/auth/send-otp` | Public | `authController.sendOTP` | `{name, email}` $\rightarrow$ Generates 6-digit OTP in `otps` & sends email via `Nodemailer` |
| **Express** | `POST /api/auth/verify-otp` | Public | `authController.verifyAndRegister` | `{name, email, password, otp}` $\rightarrow$ Verifies OTP, creates `User`, returns `{token, user}` |
| **Express** | `POST /api/auth/login` | Public | `authController.login` | `{email, password}` $\rightarrow$ Verifies `bcrypt` hash, restores deactivated user if $<15\text{d}$, returns JWT |
| **Express** | `POST /api/auth/google-login` | Public | `authController.googleLogin` | `{name, email, googleId}` $\rightarrow$ Upserts verified Google user & issues 7-day JWT |
| **Express** | `POST /api/auth/forgot-password` | Public | `authController.forgotPassword` | `{email}` $\rightarrow$ Dispatches 6-digit password reset OTP (`5-min TTL`) |
| **Express** | `POST /api/auth/reset-password` | Public | `authController.resetPassword` | `{email, otp, password}` $\rightarrow$ Verifies OTP, hashes new password, deletes OTP |
| **Express** | `GET /api/auth/me` | Bearer JWT | `authController.getMe` | Returns authenticated `req.user` profile, `travelPreferences`, `wishlist`, `savedPlaces` |
| **Express** | `PUT /api/auth/profile` | Bearer JWT | `authController.updateProfile` | Updates `name, phone, bio, profilePicture, travelPreferences, wishlist, savedPlaces` |
| **Express** | `PUT /api/auth/change-password` | Bearer JWT | `authController.changePassword` | `{currentPassword, newPassword}` $\rightarrow$ Verifies current password & updates hash |
| **Express** | `POST /api/auth/deactivate-account`| Bearer JWT | `authController.deactivateAccount` | Sets `accountStatus='deactivated'` & `deletionScheduledFor = now + 15 days` |
| **Express** | `POST /api/chat` | Bearer JWT | `chatController.handleChatMessage` | `{message, conversationId}` $\rightarrow$ Runs NLU/Reasoning; returns `type:'chat'` or `type:'itinerary'` |
| **Express** | `GET /api/chat/sessions` | Bearer JWT | `chatController.getAllConversations`| Returns past chat sessions sorted by `-updatedAt` (pruning empty unstarted sessions) |
| **Express** | `GET /api/chat/history/:id` | Bearer JWT | `chatController.getConversationHistory`| Returns `{messages[], preferences, status, itinerary}` for session `:id` |
| **Express** | `POST /api/chat/reset` | Bearer JWT | `chatController.resetChat` | Marks active sessions `completed` and starts fresh chat prompt |
| **Express** | `POST /api/trips/generate` | Bearer JWT | `tripController.generateTrip` | Validates request, geocodes, calls Python AI, enriches, saves `Trip` (`HTTP 201`) |
| **Express** | `GET /api/trips` & `POST /api/trips`| Bearer JWT | `tripController.getUserTrips / saveTrip`| Fetches user's saved trips or upserts a trip **with normalized `Trip to <Destination>` display title** |
| **Express** | `PUT /api/trips/:id` & `DELETE /:id`| Bearer JWT | `tripController.updateTrip / deleteTrip`| Updates edited trip (syncing `Conversation.lastItinerary`) or deletes trip |
| **Python** | `GET /health` | Loopback | `http_service.dispatch` | Checks `pandas, numpy, sklearn` availability $\rightarrow$ `200 {"status": "ok"}` |
| **Python** | `POST /validate-destination` | Loopback | `http_service.validate_destination`| Validates 7-district **polygon/gazetteer** scope or suggests best destination $\rightarrow$ `{supported, district_id, lat, lon}` |
| **Python** | `GET /catalog` | Loopback | `http_service.get_catalog` | Returns all 10 processed CSV collections (**`20,748` records**) for MongoDB sync |
| **Python** | `POST /generate-itinerary` | Loopback | `http_service.generate_itinerary` | Executes full KNN + Ranker + AccommKNN + BeamSearch + Greedy + ItineraryGA + BudgetGA |

### 5.4.1 Hybrid Deterministic + LLM Conversational NLU (`messageAnalyzer.js` & `conversationService.js`)
A standout design feature in `backend/services/messageAnalyzer.js` is how it combines **deterministic regular expressions** (`deterministicExtraction()`) with **LLM JSON extraction** (`analyzeMessage()`):
- **Preventing Numeric Misinterpretation:** LLMs frequently misparse `"budget for 2 people"` as `budget.amount = 2` or `"50K"` as `50`. `parseBudget()` and `isBudgetTravelerCountPhrase()` deterministically extract `NPR` amounts, `k`-multipliers ($\times 1000$), week durations ($\times 7\text{ days}$), and friend counts (`"with my 2 friends"` $\rightarrow 2 + 1 = 3\text{ travelers}$), and explicitly overwrite any conflicting LLM normalization.
- **Preserving Explicit City, Trek & Phonetic Aliases (`trainedDistricts.js` & `geocodingService.js`):** `extractSupportedDestination()` uses context-aware regular expressions, **350+ curated village/trekking aliases (`ABC`, `Mardi Himal`, `Ghandruk`, `Phulchoki`, `Sandakpur`, `Lupra`, `Chhoser`), Nepali phonetic keys (`nepaliPhoneticKey`), and fuzzy string similarity (`stringSimilarity`)** to distinguish origin phrases (`"from Kathmandu"`) from destination phrases (`"to Mardi Himal"`), resolving instant local coordinates from `LOCAL_NEPAL_COORDINATES` before querying external `OSM Photon`.
- **Upfront Trip Duration & Minimum Budget Guardrails (`backend/utils/tripLimits.js`):** **Before invoking Python optimization, `conversationService.js` and `tripGenerationService.js` enforce shared feasibility rules: trips longer than `MAX_TRIP_DAYS = 30` (`TRIP_TOO_LONG`) or budgets below `minimumBudgetFor(days, travelers) = ceil(max(5000, days * travelers * 2500) / 500) * 500` NPR (`BUDGET_TOO_LOW`) are intercepted upfront (`HTTP 422`) with warm, actionable adjustment suggestions, while duplicate budget conditions in chat prompts were eliminated for cleaner conversational UX.**

### 5.4.2 Schedule Balancing, AI Gap Enrichment, and Narrative Generation
After Python returns the raw optimized itinerary, `tripGenerationService.js` executes three post-processing services:
1. **`dailyActivityPlanner.js` (`buildDailyActivityPlan`):** Balances scheduled attractions across days (up to 3 lead stops/day), pairs requested interest matches with complementary stops, inserts `7:30 AM–8:15 AM Breakfast` and `7:00 PM–8:00 PM Dinner`, and prompts `llmService.js` to write 2–3 concrete sentences per attraction grounded strictly in its `sourceDescription`.
2. **`llmService.js` (Three-Provider `<think>`-Safe LLM Cascade) & `itineraryEnrichmentService.js` (`enrichTripWithAiModels` — 125% Budget Ceiling Reconciliation):** **`llmService.js` orchestrates a resilient multi-provider cascade across `Google Gemini (2.5-flash / 2.0-flash)`, `Alibaba Qwen DashScope (qwen-plus / qwen-turbo)`, and `Groq Cloud (qwen/qwen3-32b, openai/gpt-oss-20b, llama-3.3-70b-versatile, llama-3.1-8b-instant)`, automatically stripping `<think>...</think>` reasoning blocks (`stripThinkingTags`) and extracting balanced-brace JSON (`extractValidJsonString`). On top of this, `itineraryEnrichmentService.js` (`1,417` lines)** ensures **zero missing prices, zero missing map coordinates, zero sparse days, and strict adherence to a `125%` maximum budget ceiling (`MAX_BUDGET_OVERRUN_RATIO = 1.25`)**. It preserves verified `Yatra For Fun` hotel rates and round-trip `DoTM` intercity bus fares as non-scalable fixed costs, prices every stop and `food.csv` dish, propagates `(latitude, longitude)` coordinates across `days[].activities`, `days[].schedule`, and hotel records, **and runs up to 6 iterative pricing passes (`runPricingPass`) that proportionally scale only flexible daily allowances (`food`, `local transit`, `miscellaneous`) down to ergonomic floors so `estimatedBudget` never exceeds $1.25 \times B$ (throwing `BUDGET_TOO_LOW` if fixed costs alone exceed the cap), synchronizing identical totals across `budgetBreakdown`, `budgetAllocation`, `budgetRecommendations`, and `aiResult`.**
3. **`itineraryNarrativeService.js` (`createItineraryNarrative`):** Builds a structured plain-text summary (`buildFallbackItineraryMessage`) displaying the route, hotel stay, day-by-day timeline, `NPR` cost breakdown, and top Upgrade/Saver bullets for the chat view.

## 5.5 MONGODB AND MONGOOSE 9 ODM DATABASE IMPLEMENTATION

The database layer (`backend/models/`) is implemented using **Mongoose 9.11.2**:
- **Password Hashing & Security (`userModel.js`):** Uses a `userSchema.pre('save')` hook with `bcrypt.genSalt(10)` and `bcrypt.hash()`, while setting `select: false` on the `password` field so user queries never leak password hashes.
- **Automatic OTP Expiration (`otpModel.js`):** Defines `createdAt: { type: Date, default: Date.now, expires: 300 }`, instructing MongoDB's background TTL monitor to purge verification codes automatically after 5 minutes.
- **Idempotent Catalog Mirroring (`travelCatalogModel.js` & `travelCatalogService.js`):** Defines a compound unique index `{ catalogType: 1, sourceId: 1 }`. On startup (`syncTravelCatalog()`), Express fetches all **20,748** records from Python's `GET /catalog`, upserts them in `WRITE_BATCH_SIZE = 500` chunks with a fresh `UUID` `syncVersion`, verifies stored counts per category, and only prunes stale `syncVersion` documents after all 10 categories succeed.

## 5.6 FLUTTER CROSS-PLATFORM MOBILE FRONTEND IMPLEMENTATION

The Flutter client (`lib/`) follows a clean feature-first MVVM/Provider architecture:
- **Reactive State Providers:** `AuthProvider` (`auth_provider.dart`) manages JWT persistence, automatic `/auth/me` profile refresh on startup, biometric session binding, and 15-day account deactivation. `ChatProvider` (`chat_provider.dart`) manages multi-session chat state and attaches generated `TripModel` payloads directly to `MessageModel` bubbles so `ItineraryCard` widgets render inline inside the conversation stream. `TripProvider` (`trip_provider.dart`) manages trip generation, saving, updating, and deletion.
- **Interactive Itinerary Editor (`edit_itinerary_screen.dart`):** Allows travelers to edit trip titles, summaries, and individual daily activities (`title, startTime, endTime, category, location, estimatedCost, description`), add new activities, or delete stops. Upon saving (`_handleUpdate()`), it automatically sums `totalAttractionsPerPerson * travelers`, updates `budgetBreakdown.attractions` and `budgetBreakdown.total`, calls `PUT /api/trips/:id`, and synchronizes the updated itinerary back into `ChatProvider`.
- **Interactive Multi-Day OpenStreetMap Visualization & Chronological Schedule (`itinerary_map_card.dart`, `flutter_map ^8.1.1`, `latlong2 ^0.9.1`):** **Renders both an inline interactive map card (`ItineraryMapCard`) inside `ItineraryCard` / `ItineraryDetailScreen` and an expandable full-screen map explorer (`_FullScreenItineraryMapPage`). `extractItineraryMapPins()` extracts all scheduled daily stops across every day alongside the recommended hotel marker (`Icons.hotel`), applying golden-angle spiral de-overlapping (`deoverlapPoint`) so co-located heritage stops never occlude one another. The map renders OpenStreetMap tiles (`tile.openstreetmap.org` with automatic ArcGIS World Street Map fallback), color-coded per-day `PolylineLayer` route paths, numbered chronological stop pins, `All Days` / `Day 1..N` filter `ChoiceChip`s, automatic bounding-box camera framing (`CameraFit.bounds`), horizontal quick-focus stop chips, selected-pin summary banners (`Day · Time · Category · NPR Cost`), and chronological time-slot sorting (`sortScheduleChronologically`).**
- **Six-Page Client-Side PDF Compiler & Display-Title Normalization (`pdf_service.dart`, `trip_model.dart`, & `lib/features/itinerary/pdf/`):** **Separates clean UI and PDF cover titles (`formatTripDisplayTitle()`, rendering `Trip to <Destination>` or custom user-edited titles while stripping legacy `Trip_Itinerary_N` prefixes across `ItineraryCard`, `SavedTripsScreen`, `EditItineraryScreen`, and `cover_page.dart`) from sequential PDF download filenames (`Trip_Itinerary_N.pdf` tracked via `SharedPreferences` in `PdfService`),** using the Dart `pdf` (`pw.Document`) and `flutter_file_dialog` packages to compile a rich six-page document comprising:
  1. `cover_page.dart`: Branded cover page with trip title, destination, and travel type badge.
  2. `summary_page.dart`: Executive summary, traveler count, duration, and preferences overview.
  3. `budget_card.dart`: Complete `NPR` budget breakdown (`Accommodation, Transport, Food, Attractions, Miscellaneous, Total`) plus **Budget Intelligence (Upgrade & Saver options)**.
  4. `itinerary_day.dart`: Multi-page chronological day-by-day activity and meal schedule.
  5. `hotel_card.dart`: Selected hotel details, room type, nightly rate, room count, and total `NPR` stay cost.
  6. `restaurant_card.dart`: Recommended destination-scoped local food specialties and `NPR` price ranges.

## 5.7 SYSTEM INTEGRATION, SERIALIZATION SAFETY, AND AUTO-SPAWN LIFECYCLE

To eliminate manual multi-terminal startup errors during development and viva demonstrations, `backend/services/pythonAiClient.js` implements `ensurePythonAiService()`. When Express starts (`backend/index.js`) or before any AI request is dispatched, `pythonAiClient.js` probes `GET http://127.0.0.1:8001/health`. If the Python service is not running, Node.js automatically locates `ai_agent/.venv/Scripts/python.exe`, spawns `python -u -m http_service` as a background child process (`windowsHide: true`), and polls `/health` every `500ms` (up to 60 attempts) until the service reports `"status": "ok"`.

---

# CHAPTER 6 – TESTING, EXPERIMENTAL EVALUATION AND CRITICAL ANALYSIS

## 6.1 TESTING STRATEGY AND QUALITY ASSURANCE METHODOLOGY

A multi-layered Verification and Validation (V&V) strategy was executed across all three tiers of Smart Trip AI:
1. **Unit Testing (White-Box):** Isolated testing of individual mathematical functions, ML rankers, graph searchers, GA optimizers, NLU parsers, and Dart model serializers using Python's `unittest`, Node.js's built-in `node:test` (`assert/strict`), and Flutter's `flutter_test`.
2. **Contract & Service Integration Testing (Grey-Box):** Testing HTTP boundary contracts between Flutter $\leftrightarrow$ Express (`/api/auth`, `/api/chat`, `/api/trips`) and Express $\leftrightarrow$ Python (`/validate-destination`, `/catalog`, `/generate-itinerary`), including malformed payload rejection (`HTTP 400/422`) and service timeout handling (`HTTP 503/504`).
3. **Experimental Ablation & Multi-District Benchmarking (Quantitative Evaluation):** Empirical comparison of final algorithms against earlier prototype baselines across all seven trained Nepal districts.

## 6.2 AUTOMATED UNIT TESTING (PYTHON AI, NODE.JS BACKEND, AND FLUTTER CLIENT)

**Table 6.1: Automated Unit Test Suite Execution Results Across All Three Tiers**

| Test Suite File | Tier / Runner | Tests Count | Key Assertions & Edge Cases Verified | Status |
| :--- | :--- | :---: | :--- | :---: |
| `ai_agent/tests/test_haversine.py` | Python `unittest` | **5** | Zero distance for identical coords; symmetry $d(A,B)=d(B,A)$; Kathmandu–Pokhara geodesic accuracy ($\approx 141.6\text{ km}$); invalid input rejection | **PASS (100%)** |
| `ai_agent/tests/test_route_matrix.py` | Python `unittest` | **8** | Loads `transport.csv` (`280` routes); resolves origins/destinations case-insensitively **& reverse routes**; verifies positive distances and 4 `DoTM` fare columns | **PASS (100%)** |
| `ai_agent/tests/test_beam_search.py` | Python `unittest` | **9** | Direct **& reverse** route detection; bounded multi-leg path search ($b=5, L_{\max}=4$); cycle prevention; fare-type switching (`old, normal, deluxe, super_deluxe`) | **PASS (100%)** |
| `ai_agent/tests/test_transportation_service.py` | Python `unittest` | **14** | Priority cascade (Direct $\rightarrow$ BeamSearch $\rightarrow$ Dijkstra $\rightarrow$ Dataset Haversine estimate); **`DoTM` hub aliases (`Sauraha -> Narayangadh`); Mustang multi-leg mountain routing** | **PASS (100%)** |
| `ai_agent/tests/test_google_routes.py` | Python `unittest` | **2** | Graceful fallback when `GOOGLE_MAPS_API_KEY` is unset; transit fare parsing (`units + nanos`) & unsupported travel mode rejection | **PASS (100%)** |
| `ai_agent/tests/test_scheduler_constraints.py` | Python `unittest` | **12** | `GreedyScheduler` & `ItineraryGA` preserve $100\%$ of attractions **& coordinates**; zero overlapping timestamps; lunch break (`13:00–14:00`) & window (`09:00–18:00`) compliance | **PASS (100%)** |
| `ai_agent/tests/test_budget_ga.py` | Python `unittest` | **6** | Fixed hotel + transport cost locking; soft budget tolerance; non-negative category allocations; `Upgrade` & `Cheaper Saver` generation | **PASS (100%)** |
| `ai_agent/tests/test_http_service.py` | Python `unittest` | **15** | `/health`, `/validate-destination` (**including sub-district treks, phonetic aliases & polygon geo-coordinates**), `/catalog` (**`20,748` records**), `/generate-itinerary`, `to_json_safe` | **PASS (100%)** |
| `backend/test/chatIntelligence.test.js` | Node `node:test` | **20** | `"50K"` budget & `"2 friends"` regex override; **sub-district trek/phonetic extraction (`ABC`, `Mardi Himal`);** origin/destination disambiguation; 4-slot reasoning; catalog Q&A | **PASS (100%)** |
| `backend/test/dailyActivityPlanner.test.js` | Node `node:test` | 4 | Balances 3 activities/day; pairs interest matches with non-matching discoveries; preserves IDs; falls back cleanly if LLM returns short/invalid JSON | **PASS (100%)** |
| **`backend/test/itineraryEnrichmentService.test.js`** | **Node `node:test`** | **11** | **Multi-pass `125%` budget ceiling reconciliation; verified hotel & round-trip `DoTM` fixed-cost preservation; `<think>`-safe JSON parsing; stop/hotel coordinate & dish pricing sync** | **PASS (100%)** |
| `backend/test/travelCatalogService.test.js` | Node `node:test` | **3** | Idempotent 500-row batch `bulkWrite` sync; preserves `sourceOrder`; prunes stale `syncVersion` only after all 10 categories pass verification | **PASS (100%)** |
| `backend/test/tripGenerationService.test.js`| Node `node:test` | **11** | Request validation; `mapAiResultToTrip` mapping; **clean `Trip to <Destination>` display title generation;** Express controller `HTTP 201` envelope; Python adapter | **PASS (100%)** |
| **`backend/test/tripLimits.test.js`** | **Node `node:test`** | **13** | **`MAX_TRIP_DAYS = 30` (`TRIP_TOO_LONG`); `minimumBudgetFor(days, travelers)` (`BUDGET_TOO_LOW`); `125%` `maxAllowedBudget` cap across Chat and Trip APIs** | **PASS (100%)** |
| **`test/itinerary_map_test.dart`** | **Flutter `flutter_test`** | **6** | **`extractItineraryMapPins` multi-day & hotel pin extraction; spiral coordinate de-overlapping; `sortScheduleChronologically`; `ItineraryMapCard` widget rendering** | **PASS (100%)** |
| `test/trip_model_test.dart` & `widget_test.dart`| Flutter `flutter_test`| **4** | `GenerateTripRequest.toJson()` serialization; **`formatTripDisplayTitle()` legacy prefix stripping & custom title preservation;** `TripModel` nested budget preservation | **PASS (100%)** |
| **TOTAL AUTOMATED TESTS** | **3 Runtime Tiers** | **143** | **`71` Python AI Tests + `62` Node.js Backend Tests + `10` Flutter Client/Widget Tests** | **PASS (100%)** |

## 6.3 SYSTEM, CONTRACT, AND END-TO-END INTEGRATION TESTING

**Table 6.2: End-to-End System and Integration Test Cases (`TC-01` to `TC-24`)**

| Test ID | Feature Under Test | Input / Trigger | Expected System Output | Actual Output | Result |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **TC-01** | Email OTP Registration | `POST /api/auth/send-otp` & `/verify-otp` with valid 6-digit code | `201 Created`; `User` stored with `isVerified: true` & `bcrypt` password; OTP deleted | Matches expected | **PASS** |
| **TC-02** | Expired / Invalid OTP | Submit wrong OTP or wait $> 300\text{s}$ | `400 Bad Request`: `"Invalid or expired OTP"` | Matches expected | **PASS** |
| **TC-03** | Google OAuth 2.0 Login | `POST /api/auth/google-login` with Google account | `200 OK`; auto-creates or logs in user & returns 7-day JWT | Matches expected | **PASS** |
| **TC-04** | Biometric Fingerprint Auth | Tap fingerprint icon on `LoginScreen` (`BiometricService`) | OS biometric prompt unlocks `FlutterSecureStorage` token & routes to `HomeDashboard` | Matches expected | **PASS** |
| **TC-05** | 15-Day Account Deactivation | Deactivate in `ProfileScreen`, then log back in within 15 days | Account status restored to `'active'`, `deactivatedAt: null`, welcome-back toast shown | Matches expected | **PASS** |
| **TC-06** | Conversational Slot Filling | Send `"I want to visit Pokhara"` in Chat UI | Extracts `destination: "Pokhara"`, sets title `"Trip to Pokhara"`, asks only for `budget, travelers, interests` | Matches expected | **PASS** |
| **TC-07** | Shorthand & Group Parsing | Send `"Visit Lalitpur for a week with my 2 friends, 35K budget, food and adventure"` | Extracts `destination: "Lalitpur", duration: 7 days, travelers: 3, budget: 35000 NPR, interests: ["adventure","food"]` | Matches expected | **PASS** |
| **TC-08** | Out-of-Scope Destination | Send `"Plan a trip to Lumbini"` or `"Paris"` | `422` / `OUT_OF_SCOPE`; polite reply listing the 7 supported districts (`Kaski, Kathmandu, Chitwan, Lalitpur, Bhaktapur, Mustang, Ilam`) | Matches expected | **PASS** |
| **TC-09** | Catalog Q&A in Chat | Ask `"What local foods are famous in Pokhara?"` | Queries `travelcatalogs` (`food.csv`) and lists Sekuwa, Momo, Thakali Set without triggering itinerary generation | Matches expected | **PASS** |
| **TC-10** | Auto-Destination (`"suggest"`) | Submit `GenerateTripScreen` with destination empty (`"suggest"`), `adventure, autumn` | `destination_scope.py` scores all 7 districts and selects `Pokhara` (`D001`) with coordinates | Matches expected | **PASS** |
| **TC-11** | Multi-Room Hotel Solver | Generate trip for `5 travelers` (`room capacity = 2`) for `3 days` (`2 nights`) | `AccommodationService` allocates $\lceil 5/2 \rceil = 3\text{ rooms} \times 2\text{ nights}$ and verifies `quantity >= 3` | Matches expected | **PASS** |
| **TC-12** | Official `DoTM` Bus Routing | Generate trip `Kathmandu -> Pokhara` (`fare_type: "normal"`) | `TransportationService` returns official `DoTM` bus route (`200 km`) and exact per-person `NPR` fare | Matches expected | **PASS** |
| **TC-13** | Non-Overlapping Schedule | Generate 3-day itinerary for `Kathmandu` (`culture, heritage`) | `GreedyScheduler` + `ItineraryGA` schedules 3 stops/day (`9:00 AM–5:30 PM`) with Breakfast, Lunch, Dinner and zero overlaps | Matches expected | **PASS** |
| **TC-14** | BudgetGA & Upgrade/Saver | Generate 3-day `Pokhara` trip for `2 travelers`, `NPR 30,000` | Returns `baseline_budget`, `optimized_budget`, `upgrade_options` (e.g., Boating/Paragliding/Deluxe hotel), and `cheaper_alternatives` | Matches expected | **PASS** |
| **TC-15** | AI Cost & Sparse Day Enrichment| Generate trip where a district has unpriced stops or $<3$ stops on Day 3 | `itineraryEnrichmentService` prices all stops (`>=100 NPR`), pads Day 3 to 3 stops, and recalculates `estimatedBudget` | Matches expected | **PASS** |
| **TC-16** | Interactive Itinerary Edit | Edit Day 1 activity title & cost in `EditItineraryScreen` and tap Save | `PUT /api/trips/:id` updates MongoDB `trips`, recalculates `budgetBreakdown.total`, and syncs `Conversation.lastItinerary` | Matches expected | **PASS** |
| **TC-17** | 6-Page PDF Export **& Clean Cover Title** | Tap Download PDF icon on `ItineraryDetailScreen` | `PdfService` compiles 6 pages **with clean `Trip to <Destination>` cover header** and saves sequential file `Trip_Itinerary_N.pdf` | Matches expected | **PASS** |
| **TC-18** | Chat Session History | Open `AppDrawer -> Chat History` and select a previous session | `ChatProvider.loadSpecificSession` restores all messages and re-attaches the saved `ItineraryCard` | Matches expected | **PASS** |
| **TC-19** | Wishlist & Profile Sync | Add `Mustang` (`NPR 35,000`) in `WishlistScreen` and tap `"Plan This Trip"` | Persists in `User.wishlist` via `PUT /api/auth/profile` and pre-fills `GenerateTripScreen` | Matches expected | **PASS** |
| **TC-20** | Python Service Auto-Spawn | Stop Python process on `:8001` and trigger `/api/trips/generate` | `ensurePythonAiService()` automatically spawns `.venv\Scripts\python.exe -m http_service` and completes request | Matches expected | **PASS** |
| **TC-21** | **Sub-District Trek & Polygon Geo-Boundary** | **Request `"Plan a 4-day trek to Annapurna Base Camp"` or `"Mardi Himal"` or misspelled `"Illam"`** | **`district_boundaries.py` & `trainedDistricts.js` resolve place via phonetic gazetteer & polygon boundaries to `D001 Kaski` / `D007 Ilam` with exact coordinates** | **Matches expected** | **PASS** |
| **TC-22** | **Trip Duration & Minimum Budget Guardrails + 125% Cap** | **Submit `45 days` or `NPR 2,000` for 3 days / 2 travelers; then submit tight valid budget `NPR 15,000`** | **Rejects `45 days` (`TRIP_TOO_LONG`) and `NPR 2,000` (`BUDGET_TOO_LOW`, suggesting `NPR 15,000`) with `HTTP 422`; fits valid `NPR 15,000` plan strictly within `<= NPR 18,750` (`125%` cap)** | **Matches expected** | **PASS** |
| **TC-23** | **Interactive Multi-Day OpenStreetMap & Hotel Pin** | **Open generated trip in `ItineraryDetailScreen`, switch `All Days` / `Day 1..3` chips, and expand full-screen map** | **`ItineraryMapCard` renders all daily stops in chronological order with per-day polylines, dedicated `Hotel` marker, de-overlapped pins, and stop detail banners** | **Matches expected** | **PASS** |
| **TC-24** | **Display Title vs. Sequential PDF Naming** | **Save a newly generated Pokhara trip, view `SavedTripsScreen`, and export PDF twice** | **UI cards & PDF cover show `"Trip to Pokhara"` (`formatTripDisplayTitle`), while exported files save sequentially as `Trip_Itinerary_1.pdf`, `Trip_Itinerary_2.pdf`** | **Matches expected** | **PASS** |

## 6.4 MATHEMATICAL AND EXPERIMENTAL EVALUATION OF AI ALGORITHMS (ABLATION STUDIES)

To satisfy the AHEP-4 requirement for quantitative experimental and mathematical evaluation, three controlled **Ablation Studies** and a **Multi-District Benchmark** were conducted using 35 representative test queries (5 queries per trained district across varying group sizes $T \in [1, 6]$, durations $D \in [2, 7]$, and budgets $B \in [\text{NPR } 15,000, \text{NPR } 80,000]$).

### 6.4.1 Ablation Study 1: Unstructured Vector Embeddings vs. `AttractionKNN` + `RecommendationRanker`
During Week 2, an early prototype used text embeddings in a vector database to retrieve attractions from natural-language queries. As documented in Table 6.3, unstructured text embeddings frequently matched common words (such as *"temple"*, *"view"*, or *"Nepal"*) across wrong districts and ignored seasonal and distance constraints. Replacing vector embeddings with one-hot feature engineering (`AttractionKNN`) and the 5-factor `RecommendationRanker` increased **District Scope Precision to 100.0%** and **Top-K Interest & Season Precision@10 from 61.4% to 96.8%**, while reducing retrieval latency by $9\times$.

**Table 6.3: Ablation Study 1 — Unstructured Vector Embeddings vs. `AttractionKNN` + `RecommendationRanker`**

| Evaluation Metric | Prototype A: Text Vector Embeddings | Prototype B: Pure `AttractionKNN` (Cosine Only) | **Final Model: `AttractionKNN` + 5-Factor `RecommendationRanker` + Dataset Supplement** |
| :--- | :---: | :---: | :---: |
| **District Scope Precision (%)** | 74.3% (Cross-district leakage) | 100.0% | **100.0% (Strict district filter)** |
| **Top-10 Interest Match Precision@10 (%)** | 61.4% | 88.2% | **96.8%** |
| **Seasonal Appropriateness Rate (%)** | 54.0% (Ignored `seasonality.csv`) | 54.0% | **94.5% ($w_{\text{season}} = 0.15$)** |
| **Candidate Sufficiency on Multi-Day Trips** | 68.6% | 77.1% | **100.0% (Neighbor profile + `local_experiences.csv`)** |
| **Average Retrieval Latency (ms)** | 142.0 ms | 8.4 ms | **15.2 ms** |

### 6.4.2 Ablation Study 2: Spatial K-Means Clustering vs. `GreedyScheduler` + `ItineraryGA`
During Week 3, K-Means spatial clustering ($K = \text{number\_of\_days}$) was tested to partition attractions into daily clusters. Because K-Means only minimizes Euclidean spatial variance $\sum \|\mathbf{p}_i - \boldsymbol{\mu}_k\|^2$, it placed up to 11 attractions into a single day in dense areas (e.g., Kathmandu/Patan) while leaving rural days with 1 stop, and produced severe time-window overflows. Replacing K-Means with `GreedyScheduler` + `ItineraryGA` ($N=40, G=80$) achieved **0% timestamp overlaps**, **100% attraction retention**, and a **28.4% reduction in mean daily inter-stop travel distance**.

**Table 6.4: Ablation Study 2 — Spatial K-Means Clustering vs. `GreedyScheduler` + `ItineraryGA`**

| Scheduling Metric (Averaged over 35 Test Trips) | Prototype A: K-Means Spatial Clustering ($K=D$) | Prototype B: `GreedyScheduler` Only | **Final Pipeline: `GreedyScheduler` + `ItineraryGA` ($N=40, G=80$)** |
| :--- | :---: | :---: | :---: |
| **Daily Capacity Violation Rate ($>6$ stops/day)** | 42.9% | **0.0%** | **0.0%** |
| **Timestamp Overlap / Window Overflow Rate** | 37.1% | **0.0%** | **0.0% (Rebuilt timestamps)** |
| **Recommended Attractions Silently Dropped** | 18.5% | **0.0%** | **0.0% (100% retention)** |
| **Mean Daily Inter-Stop Travel Distance (km)** | 19.4 km | 14.8 km | **10.6 km (-28.4% vs. Greedy; -45.4% vs. K-Means)** |
| **Mean Optimization Execution Time (ms)** | 12.0 ms | 18.5 ms | **214.0 ms** |

### 6.4.3 Ablation Study 3: Naive Percentage Budget vs. Fixed-Cost Grounded `BudgetGA`
During Week 4, dividing small budgets (`NPR 15,000–20,000`) using static percentages ($35\%$ hotel, $15\%$ transport) caused the displayed category allocations to be lower than the actual hotel room rate and `DoTM` bus fare shown in the itinerary. Anchoring `BudgetGA` in real `AccommodationService` and `TransportationService` fixed costs plus `itineraryEnrichmentService` eliminated all discrepancies (**100% arithmetic consistency** between displayed stop/hotel/bus prices and `budgetBreakdown.total`).

**Table 6.5: Ablation Study 3 — Naive Percentage Allocation vs. Fixed-Cost Grounded `BudgetGA` + Enrichment**

| Budget Evaluation Metric | Prototype A: Static Percentage Split | Prototype B: `BudgetGA` without AI Enrichment | **Final System: Fixed-Cost `BudgetGA` + `itineraryEnrichmentService`** |
| :--- | :---: | :---: | :---: |
| **Hotel & Bus Cost Consistency Rate (%)** | 48.6% (Failed on tight budgets) | **100.0%** | **100.0%** |
| **Unpriced Attractions (`cost = 0` or `unknown`)** | 64.2% | 19.4% | **0.0% (100% priced in NPR)** |
| **Sparse Days ($<3$ activities/day) Rate** | 28.6% | 14.3% | **0.0% (Padded to $\ge 3$ stops/day)** |
| **Actionable Upgrade / Saver Options Generated** | None | Basic | **Up to 4 Upgrades + 4 Savers per trip** |

### 6.4.4 Multi-District End-to-End Benchmark Across All Seven Trained Districts

**Table 6.6: End-to-End Multi-District Benchmark (Standard 3-Day Trip, 2 Travelers, Origin: Kathmandu, Budget: NPR 35,000)**

| Target District (Destination) | Resolved `district_id` | Transport Route Source & One-Way Fare / Person | Selected Verified Hotel & Nightly Rate (NPR) | Scheduled Stops (3 Days) | Baseline Estimated Total (NPR) | Python AI Latency (ms) |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| **1. Kaski (`Pokhara`)** | `D001` | `DoTM` Official Bus (`NPR 1,100`) | Verified Pokhara Lakeside Hotel (`NPR 3,200/night`) | 9 stops (3/day) | `NPR 19,800` | 485 ms |
| **2. Kathmandu (`Kathmandu`)** | `D002` | Local Valley Transit (`NPR 200`) | Verified Kathmandu Heritage Stay (`NPR 2,800/night`) | 9 stops (3/day) | `NPR 16,450` | 410 ms |
| **3. Chitwan (`Sauraha`)** | `D003` | `DoTM` Official Bus (`NPR 800`) | Verified Sauraha Wildlife Resort (`NPR 3,000/night`) | 9 stops (3/day) | `NPR 19,200` | 460 ms |
| **4. Lalitpur (`Patan`)** | `D004` | Local Valley Transit (`NPR 200`) | Verified Patan Boutique Inn (`NPR 2,600/night`) | 9 stops (3/day) | `NPR 15,850` | 395 ms |
| **5. Bhaktapur (`Bhaktapur`)** | `D005` | Local Valley Transit (`NPR 200`) | Verified Bhaktapur Guest House (`NPR 2,500/night`) | 9 stops (3/day) | `NPR 15,500` | 390 ms |
| **6. Mustang (`Jomsom`)** | `D006` | `DoTM` Multi-Leg / Jeep (`NPR 2,400`) | Verified Jomsom Mountain Lodge (`NPR 3,500/night`) | 9 stops (3/day) | `NPR 24,100` | 540 ms |
| **7. Ilam (`Ilam`)** | `D007` | `DoTM` Long-Route Bus (`NPR 2,100`) | Verified Ilam Tea Garden Hotel (`NPR 2,400/night`) | 9 stops (3/day) | `NPR 20,900` | 510 ms |

## 6.5 CRITICAL EVALUATION OF ARCHITECTURE, TECHNICAL DECISIONS, AND ENGINEERING CHALLENGES

1. **Strengths of the Decoupled Three-Tier Hybrid Architecture:** Separating the Flutter UI, Express API Gateway, and Python AI engine proved to be the single most valuable architectural decision in the project. Express handles concurrent I/O, JWT security, and MongoDB transactions effortlessly, while Python leverages `scikit-learn` and `pandas` for matrix computations without blocking the Node.js event loop. Binding the Python service to loopback (`127.0.0.1:8001`) ensures that external clients can only access AI capabilities through the authenticated Express gateway.
2. **Overcoming Polyglot Integration Friction:** Initially, running two separate backend servers (Node.js and Python) created operational friction during testing. Implementing `ensurePythonAiService()` in `pythonAiClient.js`—which automatically checks `/health` and spawns the local Python `.venv` process—transformed a two-server setup into a seamless single-command developer experience (`npm run dev`).
3. **Why Hybrid ML + Grounded LLM Beat Pure Generative AI:** By restricting Gemini and Groq to NLU slot extraction and descriptive prose over pre-verified attraction IDs, Smart Trip AI remains $100\%$ functional even when internet access to LLM APIs is disabled, falling back gracefully to `deterministicExtraction()` and `buildFallbackItineraryMessage()`.

## 6.6 ETHICAL, LEGAL, SOCIAL, SECURITY, AND SUSTAINABILITY CONSIDERATIONS

In accordance with **AHEP-4 Learning Outcomes `B5` and `B8`** and the **British Computer Society (BCS) Code of Conduct** (*Public Interest, Professional Competence and Integrity, Duty to Relevant Authority, Duty to the Profession*):
- **Data Privacy and Security Compliance:** User passwords are salted and hashed using `bcrypt` (cost factor 10); authentication tokens use signed `HS256` JWTs; mobile biometric credentials are encrypted inside Android Keystore / iOS Keychain via `FlutterSecureStorage`; and users are empowered with a transparent **15-day account deactivation and permanent data purge mechanism** (`purgeExpiredDeactivatedAccounts` deletes all user records, trips, and conversations), aligning with GDPR *Right to Erasure* principles and Nepal's *Individual Privacy Act 2075 (2018)* and *Electronic Transactions Act 2063 (2008)*.
- **Algorithmic Honesty and Anti-Hallucination Safety:** Unlike ungrounded AI travel bots that mislead tourists with fabricated bus fares or unsafe trekking routes, Smart Trip AI explicitly labels price sources (`dotm_official_fare`, `Yatra For Fun`, `dataset_based_estimate`) and refuses to fabricate itineraries outside its seven validated districts.
- **Economic Inclusion and Sustainable Local Tourism:** By promoting local public buses (`DoTM`), domestic Nepali hotels (`Yatra For Fun`), and authentic regional street foods and community experiences (`food.csv`, `local_experiences.csv`), the platform supports local small-and-medium tourism enterprises (SMEs) and empowers budget-constrained students to explore Nepal responsibly.

## 6.7 COMPARISON WITH EXISTING SYSTEMS AND DISCUSSION OF RESULTS

Compared against the commercial competitors evaluated in Chapter 3 (Table 3.1), Smart Trip AI is the **only platform** that simultaneously achieves: (1) conversational NLU + structured form planning **with upfront 30-day and minimum-NPR guardrails**, (2) official Nepal `DoTM` bus fare routing **with hub aliases and Mustang mountain-corridor legs**, (3) multi-room hotel capacity **and proximity-plus-budget-share** solving from **14,754** validated Nepal rooms, (4) evolutionary non-overlapping daily scheduling (`ItineraryGA`), (5) constrained `NPR` budget optimization **with a strict `125%` budget ceiling** and Upgrade/Saver intelligence (`BudgetGA`), **(6) interactive multi-day OpenStreetMap stop, polyline, schedule, and hotel visualization (`ItineraryMapCard`),** and **(7)** free 6-page offline PDF export.

## 6.8 TECHNICAL AND OPERATIONAL LIMITATIONS

1. **Seven-District Geographic Scope:** While the seven trained districts cover Nepal's primary tourism hubs, requests for the remaining 70 districts of Nepal (e.g., Rupandehi/Lumbini or Solukhumbu/Everest) are currently rejected by the scope guard until validated datasets for those districts are curated.
2. **Periodic Scraped Inventory vs. Live OTA Booking:** Hotel room quantities and `NPR` prices reflect validated snapshots from `yatraforfun.com` rather than real-time live booking API webhooks.
3. **Road Travel Speed Assumption:** Intra-district inter-attraction travel time uses a uniform average speed (`25 km/h` over Haversine distance) rather than real-time live traffic congestion feeds.

---

# CHAPTER 7 – PROJECT MANAGEMENT, CONCLUSION AND FUTURE RECOMMENDATIONS

## 7.1 PROJECT MANAGEMENT, MILESTONE EVALUATION, AND SUPERVISOR ENGAGEMENT

The project was managed across an 8-week core development schedule (within the 12-week semester) using Git/GitHub version control (`106+ commits` across `lib`, `backend`, `ai_agent`, `yatra_hotel_scraper`, and `Documents`) and weekly formal supervision meetings with **Mr. Pawan K.C.**

**Table 7.1: Evaluation of Planned Milestones vs. Actual Completion (Weeks 1–8)**

| Week | Planned Milestone | Actual Progress & Deliverables Achieved | Verification Evidence |
| :---: | :--- | :--- | :--- |
| **Week 1** | Project setup, Git repo, Login/Register UI, initial Express + MongoDB setup | Completed Flutter UI scaffolding, Express 5 + MongoDB connection, and initial authentication screens. | Signed Weekly Report 1 (`17 Sep 2026`) |
| **Week 2** | Complete Auth (Email OTP, Google OAuth, Biometrics, Forgot Password) & System Architecture | Implemented `Nodemailer` 6-digit OTP verification, Google Sign-In, Biometric login, and initial System Architecture Diagram. | Signed Weekly Report 2 (`24 Sep 2026`) |
| **Week 3** | Data Collection, Web Scraping (`Yatra For Fun`, `DoTM`) & Preprocessing Pipeline | Built `yatra_hotel_scraper` and `ai_agent/preprocessing`; curated and validated 20,305 records across 7 districts. | Signed Weekly Report 3 (`01 Oct 2026`) |
| **Week 4** | Content-Based KNN Models (`AttractionKNN`, `AccommodationKNN`), `RecommendationRanker` & `BeamSearch` | Replaced early vector DB & K-Means prototypes with `AttractionKNN`, 5-factor `RecommendationRanker`, `AccommodationService`, and `DoTM` `BeamSearch`. | Signed Weekly Report 4 (`08 Oct 2026`) |
| **Week 5** | `GreedyScheduler`, `ItineraryGA`, `BudgetGA` & Python HTTP Microservice (`:8001`) | Completed dual Genetic Algorithms, Upgrade/Saver intelligence, `http_service.py`, and connected Express to Python & Gemini/Groq LLMs. | Signed Weekly Report 5 (`15 Oct 2026`) |
| **Week 6** | End-to-End Frontend–Backend–Python Integration, Interactive Editing & 6-Page PDF Export | Integrated `ChatProvider`, `TripProvider`, `EditItineraryScreen`, `travelCatalogService` MongoDB sync, and `PdfService`. | Signed Weekly Report 6 (`22 Oct 2026`) |
| **Week 7** | Profile Management, Wishlist, 15-Day Deactivation, Error Handling & Automated Unit/System Testing | Completed `ProfileScreen`, `WishlistScreen`, account deactivation lifecycle, and 100% passing unit test suites across Python, Node, and Flutter. | Signed Weekly Report 7 (`29 Oct 2026`) |
| **Week 8** | Final Reflective Report, A1 Academic Exhibition Poster, **Post-Review QA Enhancements,** and Final Undergraduate Thesis | Submitted Assignment 1 Reflective Report; **expanded dataset to `20,748` records with 7 district polygons, built interactive multi-day `flutter_map` view, enforced `tripLimits.js` & `125%` budget cap, refined PDF/display naming (`143` passing tests),** and completed all 6 diagrams, A1 Poster, and Final Thesis. | Weekly Report 8, **PR #1 (`a93373d`),** & Final Submission |

## 7.2 RISK MANAGEMENT AND MITIGATION ANALYSIS

**Table 7.2: Project Risk Register and Mitigation Matrix**

| Risk ID | Risk Description | Likelihood | Impact | Implemented Technical / Managerial Mitigation |
| :--- | :--- | :---: | :---: | :--- |
| **R-01** | Incomplete or inconsistent Nepal tourism & hotel pricing data | High | High | Scoped to 7 well-documented districts; built `data_validator.py` & `_assign_attraction_costs()` category fallbacks. |
| **R-02** | External LLM API (`Gemini`/`Groq`) rate limits, downtime, or refusals | Medium | High | Built multi-model cascade (`Gemini 2.5 -> 2.0 -> Groq Llama`) + `looksLikeRefusal()` filter + 100% deterministic local fallbacks. |
| **R-03** | Python AI service not running when Express receives a request | Medium | High | Implemented `ensurePythonAiService()` in `pythonAiClient.js` to auto-spawn `.venv` Python server and poll `/health`. |
| **R-04** | `502 Bad Gateway` due to `NaN` / `NumPy` types in Python JSON output | High | High | Implemented recursive `to_json_safe()` sanitizer in `http_service.py` with `allow_nan=False`. |
| **R-05** | Budget GA failing when fixed hotel + bus costs slightly exceed user budget **or user enters an impossibly low budget** | Medium | Medium | Implemented soft budget tolerance ($\min(5000, \max(500, 0.15 B))$), **upfront `tripLimits.js` validation (`<= 30 days`, `>= NPR 2,500/person/day`), multi-pass `125%` budget cap scaling,** and Cheaper Saver recommendations. |
| **R-06** | **Missing or overlapping attraction coordinates hiding stops on the mobile trip map** | **Medium** | **Medium** | **Implemented deterministic centroid-radial coordinate backfilling in `RecommendationRanker`/`GreedyScheduler`, hotel coordinate propagation, and golden-angle spiral pin de-overlapping (`deoverlapPoint`) in `itinerary_map_card.dart`.** |

## 7.3 AHEP-4 LEARNING OUTCOMES ACHIEVEMENT MATRIX

**Table 7.3: Verification of AHEP-4 Learning Outcomes (`B1`–`B18`) Achieved in This Project**

| AHEP-4 Code | Learning Outcome Definition | Where and How Demonstrated in Smart Trip AI |
| :---: | :--- | :--- |
| **B1 & B2** | Apply first principles of mathematics, statistics, and engineering to analyze broadly-defined problems and reach substantiated conclusions. | Cosine similarity vector spaces (`AttractionKNN`), multi-criteria linear utility (`RecommendationRanker`), Haversine spherical trigonometry (`haversine.py`), and evolutionary fitness functions (Chapters 2, 5, 6). |
| **B3** | Select and apply computational and analytical techniques, recognizing their limitations. | Empirical ablation studies comparing Vector DB vs. KNN, K-Means vs. `GreedyScheduler`+`ItineraryGA`, and static percentages vs. `BudgetGA` (Section 6.4 & Section 6.8). |
| **B4** | Select and evaluate technical literature to address broadly-defined problems. | Critical synthesis of 35+ peer-reviewed sources across recommender systems, TTDP, graph search, GAs, and NLU (Chapter 2). |
| **B5** | Design solutions meeting societal, user, business, cultural, environmental, and ethical needs. | Designed specifically for Nepal budget travelers in `NPR`, promoting public transit (`DoTM`) and local SMEs (Chapters 3, 4, 6.6). |
| **B6** | Apply an integrated or systems approach to solving complex problems. | End-to-end 3-tier integration of Flutter, Node.js/Express, Python AI microservice, MongoDB, and external APIs (Chapters 4 & 5). |
| **B8** | Identify and analyze ethical concerns and make reasoned choices informed by professional codes. | BCS Code of Conduct alignment, `bcrypt` hashing, `FlutterSecureStorage`, 15-day account deletion compliance, and anti-hallucination guardrails (Section 6.6). |
| **B12 & B13** | Use practical workshop/lab skills and select appropriate engineering technologies and processes. | Polyglot implementation (`Dart`, `ES Modules JS`, `Python 3.12`), automated web scraping, **district polygon geo-engineering, interactive `flutter_map` visualization,** and **143** automated unit/integration tests (Chapters 5 & 6). |
| **B15** | Apply engineering management principles, commercial context, project management, and legal matters. | 8-week Agile Scrum execution, primary market survey ($N=64$), competitor matrix, risk register, and data privacy compliance (Chapters 3, 4, 7). |
| **B17** | Communicate effectively with technical and non-technical audiences. | Six publication-grade architectural diagrams, structured thesis report, and A1 Academic Exhibition Poster (Chapter 4 & Appendix A). |
| **B18** | Plan and record self-learning and development as the foundation for lifelong learning/CPD. | Reflective evaluation of technical growth across Flutter, Express, MongoDB, ML/GA design, and weekly supervisory logs (Chapter 7 & Appendix C). |

## 7.4 PROJECT SUMMARY AND CORE CONTRIBUTIONS

Smart Trip AI successfully fulfills all seven SMART objectives established in Chapter 1:
1. **Curated and expanded a 20,748-record verified Nepal tourism dataset** across 10 domain tables and 7 districts, **reinforced by multi-vertex district boundary polygons and 350+ Nepali phonetic place aliases**.
2. **Engineered a hybrid AI/ML microservice** combining `AttractionKNN` (**501 attractions**), `RecommendationRanker`, `AccommodationKNN` **with proximity-and-budget-share hotel selection**, `BeamSearch` **with reverse-route and Mustang mountain-corridor support**, `GreedyScheduler`, `ItineraryGA`, and `BudgetGA`.
3. **Developed a resilient Node.js/Express 5 & MongoDB backend** with hybrid regex-plus-LLM conversational NLU (**3-provider `Gemini`/`Qwen`/`Groq` `<think>`-safe cascade**), 4-slot reasoning, **upfront 30-day & minimum-budget guardrails (`tripLimits.js`), multi-pass `125%` budget ceiling reconciliation,** and idempotent catalog syncing.
4. **Built a full-featured Flutter mobile application** with `Provider` state management, Google OAuth, biometric login, multi-session chat, **interactive multi-day OpenStreetMap stop, polyline, schedule, and hotel mapping (`ItineraryMapCard`),** interactive itinerary editing, and 6-page offline PDF export **with clean display-title normalization, verified by 143 passing automated tests**.

## 7.5 FUTURE ENHANCEMENTS AND RESEARCH RECOMMENDATIONS

1. **Expansion to All 77 Districts and High-Altitude Trekking Corridors:** Extend the `yatra_hotel_scraper`, `DoTM` route collector, and curated workbook to cover all 77 districts across Nepal's 7 provinces, incorporating altitude acclimatization constraints for multi-week treks (Everest Base Camp, Annapurna Circuit, Langtang).
2. **Real-Time Meteorological and Road-Status Integration:** Connect the daily scheduler to live Department of Hydrology and Meteorology (`DHM Nepal`) weather APIs and Department of Roads landslide/highway alerts to dynamically swap outdoor viewpoints for indoor museums on rainy days.
3. **Direct Domestic Payment Gateway & OTA Booking Integration:** Integrate Nepal digital wallets (`eSewa`, `Khalti`, `connectIPS`) and live hotel/bus booking APIs so users can reserve their selected room and bus seat directly from `ItineraryDetailScreen`.
4. **Containerized Cloud Deployment (`Docker Compose` & `Redis`):** Package the Express API, Python AI service, and a Redis caching layer into a unified `docker-compose.yml` deployment for horizontal cloud scaling.

## 7.6 CONCLUSION

The development of **Smart Trip AI** demonstrates that the most effective architecture for domain-specific AI applications is not an unconstrained, black-box Large Language Model, but rather a **principled hybrid system** in which conversational LLMs handle natural human interaction while interpretable machine learning (`KNN`), heuristic graph search (`Beam Search`), and evolutionary algorithms (`ItineraryGA` and `BudgetGA`) govern factual retrieval, spatial routing, chronological scheduling, and financial optimization. By grounding every recommendation in a validated **20,748-record** Nepal dataset **with polygon geo-boundaries, strict `125%` budget-ceiling reconciliation, and interactive multi-day OpenStreetMap visualization**, Smart Trip AI transforms travel planning for students, tourists, and budget travelers in Nepal from hours of fragmented research into a reliable, editable, **spatially interactive,** and verifiable multi-day itinerary generated in seconds.

---

# REFERENCES

- Adomavicius, G. and Kwon, Y. (2007) 'New recommendation techniques for multicriteria rating systems', *IEEE Intelligent Systems*, 22(3), pp. 48–55.
- Borràs, J., Moreno, A. and Valls, A. (2014) 'Intelligent tourism recommender systems: A survey', *Expert Systems with Applications*, 41(16), pp. 7370–7389.
- British Computer Society (BCS) (2022) *BCS Code of Conduct for Members*. Swindon: BCS, The Chartered Institute for IT.
- Buhalis, D. and Law, R. (2008) 'Progress in information technology and tourism management: 20 years on and 10 years after the Internet—The state of eTourism research', *Tourism Management*, 29(4), pp. 609–623.
- Burke, R. (2002) 'Hybrid recommender systems: Survey and experiments', *User Modeling and User-Adapted Interaction*, 12(4), pp. 331–370.
- Cover, T. and Hart, P. (1967) 'Nearest neighbor pattern classification', *IEEE Transactions on Information Theory*, 13(1), pp. 21–27.
- Department of Transport Management (DoTM) (2025) *Official Inter-District Public Passenger Transport Fare Schedule*. Kathmandu: Ministry of Physical Infrastructure and Transport, Government of Nepal. Available at: https://dotm.gov.np/pages/find-rental-rates/ (Accessed: 6 October 2026).
- Express.js (2025) *Express 5.x API Reference Documentation*. OpenJS Foundation. Available at: https://expressjs.com/ (Accessed: 28 October 2026).
- Fielding, R.T. (2000) *Architectural Styles and the Design of Network-based Software Architectures*. PhD Thesis. University of California, Irvine.
- Flutter (2025) *Flutter Documentation – Building Cross-Platform Applications with Dart*. Mountain View, CA: Google LLC. Available at: https://docs.flutter.dev/ (Accessed: 28 October 2026).
- Gamma, E., Helm, R., Johnson, R. and Vlissides, J. (1994) *Design Patterns: Elements of Reusable Object-Oriented Software*. Reading, MA: Addison-Wesley.
- Gavalas, D., Konstantopoulos, C., Mastakas, K. and Pantziou, G. (2014) 'Mobile recommender systems in tourism', *Journal of Network and Computer Applications*, 39, pp. 319–333.
- Goldberg, D.E. (1989) *Genetic Algorithms in Search, Optimization, and Machine Learning*. Reading, MA: Addison-Wesley.
- Google Cloud (2025) *Google Routes API v2 and Gemini API Documentation*. Mountain View, CA: Google LLC.
- Harris, C.R. et al. (2020) 'Array programming with NumPy', *Nature*, 585(7825), pp. 357–362.
- Holland, J.H. (1992) *Adaptation in Natural and Artificial Systems: An Introductory Analysis with Applications to Biology, Control, and Artificial Intelligence*. Cambridge, MA: MIT Press.
- Ji, Z., Lee, N., Frieske, R., Yu, T., Su, D., Xu, Y., Ishii, E., Bang, Y.J., Madotto, A. and Fung, P. (2023) 'Survey of hallucination in natural language generation', *ACM Computing Surveys*, 55(12), pp. 1–38.
- Jones, M., Bradley, J. and Sakimura, N. (2015) *JSON Web Token (JWT) — RFC 7519*. Internet Engineering Task Force (IETF).
- Jurafsky, D. and Martin, J.H. (2024) *Speech and Language Processing*. 3rd edn. Stanford, CA: Stanford University.
- Kolb, D.A. (1984) *Experiential Learning: Experience as the Source of Learning and Development*. Englewood Cliffs, NJ: Prentice-Hall.
- Komoot Photon (2025) *Photon OpenStreetMap Geocoder API Documentation*. Available at: https://photon.komoot.io/ (Accessed: 15 October 2026).
- Lowerre, B.T. (1976) *The HARPY Speech Recognition System*. PhD Thesis. Carnegie Mellon University.
- MacQueen, J. (1967) 'Some methods for classification and analysis of multivariate observations', *Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability*, Volume 1: Statistics, pp. 281–297.
- McKinney, W. (2010) 'Data structures for statistical computing in Python', *Proceedings of the 9th Python in Science Conference (SciPy 2010)*, pp. 56–61.
- Ministry of Culture, Tourism and Civil Aviation (MoCTCA) (2025) *Nepal Tourism Statistics Annual Report*. Kathmandu: Government of Nepal.
- MongoDB (2025) *MongoDB Manual and Mongoose 9 ODM Documentation*. New York: MongoDB Inc. Available at: https://www.mongodb.com/docs/ (Accessed: 29 October 2026).
- Object Management Group (OMG) (2017) *OMG Unified Modeling Language (OMG UML) Version 2.5.1*. Needham, MA: OMG.
- Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V. and Vanderplas, J. (2011) 'Scikit-learn: Machine learning in Python', *Journal of Machine Learning Research*, 12, pp. 2825–2830.
- Provos, N. and Mazières, D. (1999) 'A future-adaptable password scheme', *Proceedings of the USENIX Annual Technical Conference*, pp. 81–91.
- Ricci, F., Rokach, L. and Shapira, B. (2015) *Recommender Systems Handbook*. 2nd edn. New York: Springer.
- Russell, S. and Norvig, P. (2020) *Artificial Intelligence: A Modern Approach*. 4th edn. Hoboken, NJ: Pearson.
- Schwaber, K. and Sutherland, J. (2020) *The Scrum Guide: The Definitive Guide to Scrum*. Scrum.org.
- Schön, D.A. (1983) *The Reflective Practitioner: How Professionals Think in Action*. New York: Basic Books.
- Sinnott, R.W. (1984) 'Virtues of the Haversine', *Sky and Telescope*, 68(2), p. 159.
- Sommerville, I. (2016) *Software Engineering*. 10th edn. Harlow: Pearson Education.
- Vansteenwegen, P., Souffriau, W. and Van Oudheusden, D. (2011) 'The orienteering problem: A survey', *European Journal of Operational Research*, 209(1), pp. 1–10.
- Wörndl, W., Hefele, A. and Herzog, D. (2017) 'Recommending a sequence of interesting places for tourist trips', *Information Technology & Tourism*, 17(1), pp. 31–54.

---

# APPENDICES

## APPENDIX A: ONE-PAGE ACADEMIC EXHIBITION POSTER

In accordance with the `CIS017-3` Assignment 2 specification (*"A copy of the poster must be attached as an appendix to the project report"*), **Figure A.1** presents the complete one-page A1 Academic Exhibition Poster prepared for the University of Bedfordshire Poster Exhibition Day and Viva Voce examination.

![Figure A.1: One-Page Academic Exhibition Poster for Smart Trip AI](C:\Users\Kiran\Desktop\smart_trip_ai\Documents\Architecture_Diagrams\7_Academic_Exhibition_Poster.png)

*Figure A.1: One-Page Academic Exhibition Poster (`7_Academic_Exhibition_Poster.png`) summarizing the problem motivation, 7-district scope, multi-tier architecture, KNN/BeamSearch/GA algorithms, experimental ablation results, and future work.*

---

## APPENDIX B: SYSTEM INSTALLATION, CONFIGURATION, AND USER GUIDE

### B.1 Prerequisites
- **Flutter SDK:** `>= 3.10.0` (Dart `>= 3.0.0`) with Android Studio / Android Emulator or physical Android/iOS device.
- **Node.js:** `>= 20.x` (ES Modules support) and `npm`.
- **Python:** `Python 3.12+` with `venv` virtual environment located at `ai_agent/.venv`.
- **Database:** Local `MongoDB` instance or `MongoDB Atlas` URI configured in `backend/.env`.

### B.2 Step-by-Step Startup Instructions
1. **Initialize the Python AI Microservice (`ai_agent/`):**
   ```powershell
   cd ai_agent
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -u -m http_service
   ```
   *Note: The service listens on `http://127.0.0.1:8001`. Even if you skip starting it manually, the Express backend (`pythonAiClient.js`) will automatically spawn it from `ai_agent/.venv` when Express starts.*

2. **Start the Node.js / Express 5 Backend (`backend/`):**
   Configure `backend/.env` (see `backend/.env.example` for `PORT=5000`, `MONGODB_URI`, `JWT_SECRET`, `EMAIL_HOST/USER/PASSWORD`, `GEMINI_API_KEY`, **`QWEN_API_KEY`,** `GROQ_API_KEY`, `PYTHON_AI_BASE_URL=http://127.0.0.1:8001`), then run:
   ```powershell
   cd backend
   npm install
   npm run dev
   ```
   *On startup, Express connects to MongoDB, verifies/spawns the Python AI service, and synchronizes all **20,748** catalog records into the `travelcatalogs` collection.*

3. **Launch the Flutter Mobile Application (`root`):**
   - For **Android Emulator**:
     ```powershell
     flutter run --dart-define=API_BASE_URL=http://10.0.2.2:5000/api
     ```
   - For **Physical Android Device** on the same Wi-Fi LAN (replace with host machine's LAN IP):
     ```powershell
     flutter run --dart-define=API_BASE_URL=http://192.168.1.50:5000/api
     ```

4. **Running the Automated Test Suites:**
   - **Backend Tests:** `cd backend && npm test`
   - **Python AI Tests:** `$env:PYTHONPATH="ai_agent"; .\ai_agent\.venv\Scripts\python.exe -m unittest discover -s ai_agent/tests -p "test_*.py"`
   - **Flutter Tests:** `flutter test`

---

## APPENDIX C: WEEKLY PROGRESS REPORTS SUMMARY (WEEKS 1–8)

All weekly progress reports (`Week 1` to `Week 8`) were reviewed and signed by Project Supervisor **Mr. Pawan K.C.** (`Documents/Weekly Folder/Week_1` through `Week_8`):
- **Week 1 (`17 Sep 2026`):** Initialized Flutter, Express, Python, and MongoDB repositories; built Login, Register, and Home UI scaffolds. *Supervisor Feedback: Complete email signup feature, create separate folders in version control, and develop final document and reflective report gradually.*
- **Week 2 (`24 Sep 2026`):** Completed email OTP verification, Google OAuth 2.0, Forgot Password, Terms & Privacy, Biometric setup, and initial System Architecture Diagram. *Supervisor Feedback: Add the data for the system and build & train your model for the correct recommendation.*
- **Week 3 (`01 Oct 2026`):** Completed Nepal dataset collection, Yatra hotel scraping, DoTM fare collection, and preprocessing validation across 7 districts. *Supervisor Feedback: Project on track. Continue with data study and model training. Work on the reflective report.*
- **Week 4 (`08 Oct 2026`):** Implemented `BeamSearch` transport routing, source-backed `BudgetGA`, `AttractionKNN`, `AccommodationKNN`, and `RecommendationRanker`. *Supervisor Feedback: Project on track. Work on the visualization of the recommendation module. Work on the reflective report.*
- **Week 5 (`15 Oct 2026`):** Integrated KNN, ranking, transport, accommodation, and `BudgetGA` into `ItineraryService`; connected Python HTTP service to Node.js backend and PDF generation.
- **Week 6 (`22 Oct 2026`):** Connected Flutter frontend to Express backend and Python AI service; verified conversational chat and form-based itinerary generation workflows.
- **Week 7 (`29 Oct 2026`):** Completed Profile, Wishlist, Saved Places, 15-day account deactivation, interactive itinerary editing, PDF export testing, and full unit/integration test suites. *Supervisor Feedback: Work on finalizing the reflective report for submission. Work on QA and bug fixing.*
- **Week 8 (`Nov–Dec 2026`):** Finalized Assignment 1 Reflective Report, **completed post-review dataset & polygon boundary expansion (`20,748` records), interactive multi-day `flutter_map` view with hotel & stop pins, `tripLimits.js` & `125%` budget ceiling reconciliation, clean PDF/display naming (`143` automated tests passing),** all 6 high-resolution architectural diagrams, A1 Exhibition Poster, and Assignment 2 Final Undergraduate Thesis.

---

## APPENDIX D: KEY SOURCE CODE EXTRACTS AND JSON API CONTRACTS

### D.1 Sample Request to Python AI Microservice (`POST http://127.0.0.1:8001/generate-itinerary`)
```json
{
  "origin": "Kathmandu",
  "destination": "Pokhara",
  "interests": ["nature", "adventure", "culture"],
  "season": "autumn",
  "number_of_days": 3,
  "travelers": 2,
  "budget": 30000,
  "user_latitude": 28.2096,
  "user_longitude": 83.9856,
  "fare_type": "normal",
  "hotel_max_price_per_night": 6000.0,
  "max_distance_km": 50.0,
  "preferred_duration_hours": 2.0,
  "top_k": 12,
  "travel_type": "friends"
}
```

### D.2 Sample Persisted MongoDB `Trip` Document (`trips` Collection)
```json
{
  "_id": "6739a8f1c2e4b91d884102a5",
  "userId": "6739a104c2e4b91d88410101",
  "title": "Trip to Pokhara",
  "destination": "Pokhara",
  "travelType": "friends",
  "summary": "3 day itinerary with 9 scheduled attractions in Pokhara.",
  "estimatedBudget": 19800,
  "budgetCurrency": "NPR",
  "totalDays": 3,
  "status": "saved",
  "budgetBreakdown": {
    "accommodation": 6400,
    "transport": 2200,
    "food": 7200,
    "attractions": 2200,
    "miscellaneous": 1800,
    "total": 19800,
    "attractions_cost_status": "complete"
  },
  "budgetAllocation": {
    "accommodation": 6400,
    "transport": 2200,
    "food": 10500,
    "attractions": 6900,
    "miscellaneous": 4000,
    "total": 30000
  },
  "budgetRecommendations": {
    "status": "within_budget",
    "within_budget": true,
    "requested_budget_npr": 30000,
    "estimated_total_npr": 19800,
    "remaining_budget_npr": 10200
  }
}
```
