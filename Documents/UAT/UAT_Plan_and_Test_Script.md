# Smart Trip AI – User Acceptance Testing (UAT) Plan & Tester Guide

## 1. Overview & Objectives

**User Acceptance Testing (UAT)** validates that **Smart Trip AI** satisfies real end-user needs in realistic travel-planning scenarios before final academic demonstration/sign-off (`CIS017-3`). Unlike unit and integration tests (which verify internal code and API contracts), UAT evaluates the system from the traveler's perspective across five pillars:

1. **Functional Completeness:** Can real users complete registration, AI chat planning, form-based planning, itinerary editing, map exploration, and PDF export end-to-end?
2. **Conversational NLU Naturalness:** Does the AI chat understand everyday phrasing, Nepal place names/treks, shorthand budgets (`30K`), and group sizes (`with 2 friends`)?
3. **Nepal Budget & Schedule Realism:** Do hotel allocations, official `DoTM` bus fares, local food costs (`NPR`), daily time slots (`9:00 AM – 6:00 PM`), and Upgrade/Saver options feel trustworthy?
4. **Guardrails & Error Handling:** Does the app politely guide users when they enter unsupported districts (outside the 7 trained districts) or unrealistic budgets/durations?
5. **Usability & Perceived Value:** Is the Flutter interface intuitive, responsive, and noticeably faster than juggling multiple travel apps?

---

## 2. Recommended Target Participants

Aim for **10 to 15 testers** across your primary personas so your results provide strong empirical evidence for Chapter 6 of your report:

| User Group | Recommended Count | Why Include Them |
| :--- | :---: | :--- |
| **University Students / Budget Travelers** | 5–6 | Primary target audience struggling with tight `NPR` budgets |
| **Frequent Domestic Travelers in Nepal** | 2–3 | Can judge hotel/bus cost realism and local attraction quality across districts |
| **First-Time / Casual Tourists** | 2–3 | Tests UI clarity, Auto-Destination (`Suggest`), and PDF export usefulness |
| **Software / IT Peers** | 2–3 | Spots edge-case input bugs, guardrails, and UI responsiveness |

---

## 3. Pre-Session Checklist (For You Before Handing App to Testers)

1. **Backend & Python AI Service Running:**
   - Start Express (`cd backend && npm run dev`). Note that `ensurePythonAiService()` auto-spawns the Python AI service on `127.0.0.1:8001`, or you can start `ai_agent` manually (`.\.venv\Scripts\python.exe -u -m http_service`).
2. **Mobile Device / Emulator Ready:**
   - **Same Wi-Fi Physical Android Phone:** Run or build APK with `--dart-define=API_BASE_URL=http://<YOUR_PC_LAN_IP>:5000/api` (ensure phone and laptop are on the same Wi-Fi/hotspot).
   - **Android Emulator:** `flutter run --dart-define=API_BASE_URL=http://10.0.2.2:5000/api`.
3. **Share the UAT Test Scenarios (Section 4 below) + Google Form Link** with each tester.

---

## 4. Hands-On UAT Scenarios (Give This Sheet to Testers)

Ask each tester to spend **8–10 minutes** trying the tasks below in **Smart Trip AI**, then submit the **Google Form**:

| Task ID | Scenario Name | What the Tester Should Do | Expected Acceptance Outcome |
| :--- | :--- | :--- | :--- |
| **UAT-01** | **Sign Up / Login** | Register with Email + 6-digit OTP, sign in with Google, or test Fingerprint login (if returning). | Smooth login into Home Dashboard without errors. |
| **UAT-02** | **AI Chat Trip Planning** | Open AI Chat and type a natural request, e.g.: *"I want to visit Pokhara from Kathmandu for 3 days with 2 friends on a 35K budget, we like nature and adventure"* (or ask *"What local foods are famous in Bhaktapur?"*). | Chat extracts details accurately, asks only missing info (if any), answers Q&A, and generates a complete trip card. |
| **UAT-03** | **Guardrails & Scope Check** | Try an unsupported destination (e.g., *"Plan a trip to Lumbini"*) OR an unrealistically tiny budget (e.g., `NPR 1,500` for 3 days). | App does **not** crash or hallucinate fake hotels; politely explains the 7 supported Nepal districts or suggests a realistic minimum budget. |
| **UAT-04** | **Structured Form & Auto-Suggest** | Go to **Generate Trip**, leave destination on **Suggest / Auto**, pick interests (e.g., *Culture, Heritage* or *Tea Gardens, Nature*), duration, travelers, and budget, then generate. | AI recommends one of the 7 trained districts (`Kaski, Kathmandu, Chitwan, Lalitpur, Bhaktapur, Mustang, Ilam`) matching preferences. |
| **UAT-05** | **Budget & Schedule Review** | Open the generated itinerary and inspect: (a) Day 1..N timestamps (`9 AM – 6 PM`), (b) Hotel rooms & `DoTM` bus fare in `NPR`, and (c) **Upgrade** & **Saver** options. | Non-overlapping daily schedule, realistic `NPR` breakdown within budget ceiling, and clear Upgrade/Saver choices. |
| **UAT-06** | **Interactive Multi-Day Map** | On the Itinerary screen, view the OpenStreetMap card, switch between `All Days` and `Day 1 / Day 2` filter chips, tap a stop/hotel pin, and open full-screen map. | Pins for attractions and hotel appear in order with route lines and readable stop details. |
| **UAT-07** | **Edit & Save Trip** | Tap **Edit Itinerary**, rename an activity or adjust its cost, tap **Save**, and verify it appears under **Saved Trips**. | Changes persist immediately and total `NPR` budget updates automatically. |
| **UAT-08** | **Offline 6-Page PDF Export** | Tap the **Download / Export PDF** button on the itinerary detail screen and open the saved PDF. | Clean 6-page `Trip_Itinerary_N.pdf` generated with `"Trip to <Destination>"` cover, summary, daily plan, hotel, food, and budget cards. |

---

## 5. Acceptance Criteria & How to Report UAT in Chapter 6

Once you collect responses in your Google Form (click **"Link to Sheets"** in the Google Forms **Responses** tab), evaluate your UAT against these standard software engineering acceptance thresholds:

- **Task Pass Rate (`Question 6`):** Target **$\ge 85\%$** of executed tasks marked *"Pass (Worked Smoothly)"* or *"Pass with Minor Issue"*, with **$0\%$ critical blockers** on core trip generation.
- **Quantitative Usability & AI Quality (`Questions 8–15`, 5-Point Likert Scale):**
  - Compute the **Mean ($\mu$)** and **Standard Deviation ($\sigma$)** for each of the 8 Likert metrics (Target: **Mean $\ge 4.0 / 5.0$**).
  - Convert overall mean to a percentage satisfaction score ($\frac{\mu}{5} \times 100\%$).
- **Final Sign-Off Rate (`Question 19`):** Target **$\ge 90\%$** of testers selecting *"Accepted"* or *"Accepted with Minor Suggestions"*.
- **Actionable Defect Log (`Questions 17–18`):** Summarize any minor UI/UX issues reported by testers in a short table in **Chapter 6 (Section 6.3.2 / Section 6.5)** showing either the immediate fix applied or how it informs **Section 7.5 Future Enhancements**.
