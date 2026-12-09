/**
 * ============================================================================
 * SMART TRIP AI - 1-CLICK GOOGLE FORM GENERATOR FOR USER ACCEPTANCE TESTING
 * ============================================================================
 *
 * HOW TO CREATE YOUR GOOGLE FORM IN 30 SECONDS:
 * 1. Open https://script.google.com and click "+ New project".
 * 2. Delete any starter code in Code.gs and paste this entire file.
 * 3. Click the Save icon (Ctrl+S), then click "Run" at the top toolbar
 *    (ensure `createSmartTripUATForm` is selected in the dropdown).
 * 4. Click "Review permissions" -> choose your Google account ->
 *    "Advanced" -> "Go to Untitled project (unsafe)" -> "Allow".
 * 5. Look at the "Execution log" at the bottom for:
 *      - EDIT URL (to customize theme or view responses)
 *      - SHAREABLE LIVE URL (to send to your UAT testers!)
 */

function createSmartTripUATForm() {
  var form = FormApp.create('Smart Trip AI – User Acceptance Testing (UAT) & Feedback Form');

  form.setDescription(
    'Thank you for participating in the User Acceptance Testing (UAT) of Smart Trip AI — ' +
    'a budget-aware AI travel itinerary planning mobile application for Nepal ' +
    '(covering Kaski/Pokhara, Kathmandu, Chitwan, Lalitpur, Bhaktapur, Mustang, and Ilam).\n\n' +
    'Purpose: This evaluation assesses functional accuracy, budget realism (in NPR), ' +
    'AI chat responsiveness, map/PDF usability, and overall user satisfaction as part of the ' +
    'CIS017-3 Undergraduate Project.\n\n' +
    'Estimated time: 5–8 minutes after testing the app.'
  );

  form.setCollectEmail(false);
  form.setProgressBar(true);
  form.setAllowResponseEdits(true);
  form.setConfirmationMessage(
    'Thank you for testing Smart Trip AI! Your feedback has been recorded and will directly help evaluate and improve the platform.'
  );

  // ==========================================================================
  // SECTION 1: INFORMED CONSENT & TESTER PROFILE
  // ==========================================================================
  form.addCheckboxItem()
    .setTitle('1. Informed Consent')
    .setHelpText(
      'Participation is voluntary and anonymous. No personal credentials or sensitive data are collected. ' +
      'Aggregated results will be used solely for academic evaluation and software improvement.'
    )
    .setChoiceValues([
      'I understand the purpose of this testing session and voluntarily agree to participate.'
    ])
    .setRequired(true);

  form.addTextItem()
    .setTitle('2. Tester Alias or Initials (Optional)')
    .setHelpText('Example: Tester-01 or K.B. (Leave blank to remain completely anonymous)')
    .setRequired(false);

  form.addMultipleChoiceItem()
    .setTitle('3. Which category best describes you?')
    .setChoiceValues([
      'University Student / Budget Traveler',
      'Frequent Domestic Traveler in Nepal',
      'First-Time / Casual Tourist',
      'Software / IT Student or Developer',
      'Academic Supervisor / Evaluator'
    ])
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('4. How do you usually plan trips in Nepal before using Smart Trip AI?')
    .setChoiceValues([
      'Multiple separate apps/websites (Google, Instagram/TikTok, Booking sites, Maps)',
      'Asking friends, family, or local travel agencies',
      'General AI chatbots (ChatGPT, Gemini, etc.)',
      'Spontaneous / Minimal advance planning'
    ])
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('5. Which test environment did you use to run Smart Trip AI?')
    .setChoiceValues([
      'Physical Android Phone (APK / USB / LAN)',
      'Android Emulator',
      'Guided Live Demo / Shared Device'
    ])
    .setRequired(true);

  // ==========================================================================
  // SECTION 2: HANDS-ON UAT SCENARIO CHECKLIST (PASS / FAIL MATRIX)
  // ==========================================================================
  form.addPageBreakItem()
    .setTitle('Section 2: Core Feature & Task Verification')
    .setHelpText(
      'Please try the core workflows in Smart Trip AI and record whether each feature worked as expected.'
    );

  form.addGridItem()
    .setTitle('6. Functional UAT Task Results')
    .setHelpText(
      'Mark the outcome for each test task you performed during your session.'
    )
    .setRows([
      'UAT-01: Account Sign-Up / Login (Email OTP, Google Sign-In, or Biometric Login)',
      'UAT-02: AI Chat Trip Planning (e.g., "3-day Pokhara trip for 2 friends on 30K NPR budget")',
      'UAT-03: Input Guardrails & Scope Handling (Polite response for unsupported cities or unrealistic low budgets)',
      'UAT-04: Structured Form & Auto-Destination ("Suggest" mode recommending a Nepal district)',
      'UAT-05: Itinerary View, NPR Budget Breakdown (Hotel + DoTM Bus + Food) & Upgrade/Saver Options',
      'UAT-06: Interactive Multi-Day Map (Switching Day 1..N chips, viewing Hotel & Attraction pins)',
      'UAT-07: Edit Itinerary & Save Trip (Modifying an activity/cost and saving changes)',
      'UAT-08: Offline PDF Export (Downloading and opening the 6-page Trip Itinerary PDF)'
    ])
    .setColumns([
      'Pass (Worked Smoothly)',
      'Pass with Minor Issue',
      'Fail (Did Not Work)',
      'Did Not Test'
    ])
    .setRequired(true);

  form.addCheckboxItem()
    .setTitle('7. Which Nepal destination(s) did you test during your session?')
    .setChoiceValues([
      'Kaski (Pokhara / Sarangkot / ABC / Mardi Himal / Ghandruk)',
      'Kathmandu (Thamel / Durbar Square / Sundarijal / Kirtipur)',
      'Chitwan (Sauraha / Bharatpur / Meghauli)',
      'Lalitpur (Patan / Godawari / Bungamati)',
      'Bhaktapur (Durbar Square / Nagarkot / Changunarayan)',
      'Mustang (Jomsom / Muktinath / Marpha / Lo Manthang)',
      'Ilam (Kanyam / Antu Danda / Sandakpur)',
      'Auto-Destination ("Suggest" Mode)'
    ])
    .setRequired(true);

  // ==========================================================================
  // SECTION 3: AI QUALITY, BUDGET REALISM & SYSTEM USABILITY (1–5 LIKERT)
  // ==========================================================================
  form.addPageBreakItem()
    .setTitle('Section 3: Usability, AI Quality & Budget Accuracy')
    .setHelpText(
      'Rate your level of agreement with each statement on a scale from 1 (Strongly Disagree) to 5 (Strongly Agree).'
    );

  form.addScaleItem()
    .setTitle('8. Ease of Use: The app interface is intuitive, clean, and easy to navigate without external help.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  form.addScaleItem()
    .setTitle('9. Conversational AI Experience: The AI Chat understood my travel inputs (budget, group size, interests, Nepal places) naturally and asked relevant follow-up questions.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  form.addScaleItem()
    .setTitle('10. Daily Schedule Realism: The generated day-by-day schedule had logical timing (9 AM – 6 PM), realistic attractions, and no overlapping activities.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  form.addScaleItem()
    .setTitle('11. Nepal NPR Budget Accuracy: The estimated hotel rooms, DoTM bus fares, food costs, and Upgrade/Saver options felt realistic for budget travel in Nepal.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  form.addScaleItem()
    .setTitle('12. Interactive Map & Offline PDF Value: The multi-day route map and exported 6-page PDF itinerary are practical to use during an actual trip.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  form.addScaleItem()
    .setTitle('13. Response Speed & Stability: Trip generation, chat replies, and screen transitions responded within an acceptable time without crashes.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  form.addScaleItem()
    .setTitle('14. Advantage Over Manual Planning: Smart Trip AI saves significant time and effort compared to planning across multiple separate apps or raw ChatGPT prompts.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  form.addScaleItem()
    .setTitle('15. Overall Acceptance: Overall, Smart Trip AI meets my expectations as a budget-conscious travel planner, and I would recommend it to other travelers.')
    .setBounds(1, 5)
    .setLabels('Strongly Disagree', 'Strongly Agree')
    .setRequired(true);

  // ==========================================================================
  // SECTION 4: OPEN FEEDBACK, BUGS & FINAL SIGN-OFF
  // ==========================================================================
  form.addPageBreakItem()
    .setTitle('Section 4: Qualitative Feedback & Acceptance Decision')
    .setHelpText('Your honest observations help identify edge-case bugs and prioritize future improvements.');

  form.addCheckboxItem()
    .setTitle('16. Which features of Smart Trip AI did you find MOST valuable? (Select up to 3)')
    .setChoiceValues([
      'Natural Language AI Chat Trip Planner',
      'Auto-Destination ("Suggest") Recommendation',
      'Grounded NPR Budget Breakdown + Upgrade/Saver Alternatives',
      'Verified Hotel Room & Official DoTM Bus Fare Matching',
      'Interactive Multi-Day OpenStreetMap & Hotel Pins',
      'Editable Day-by-Day Itinerary',
      '6-Page Offline PDF Itinerary Export',
      'Wishlist & Saved Trips History'
    ])
    .setRequired(true);

  form.addParagraphTextItem()
    .setTitle('17. Did you encounter any bugs, errors, confusing UI elements, or inaccurate recommendations? (If none, write "None")')
    .setHelpText('Please mention what you typed/tapped and what happened.')
    .setRequired(true);

  form.addParagraphTextItem()
    .setTitle('18. What single improvement or new feature would make Smart Trip AI even better for you?')
    .setHelpText('Examples: more Nepal districts beyond the 7 districts, Nepali language toggle, direct hotel/bus booking, live weather, etc.')
    .setRequired(false);

  form.addMultipleChoiceItem()
    .setTitle('19. Final UAT Sign-Off Decision')
    .setChoiceValues([
      'Accepted – Ready for release / demonstration as is',
      'Accepted with Minor Suggestions – Core flows work well; minor polish suggested',
      'Conditionally Accepted – Needs fixes to specific issues noted above',
      'Rejected – Major functional blockers prevented completing a trip plan'
    ])
    .setRequired(true);

  Logger.log('====================================================');
  Logger.log('SMART TRIP AI UAT GOOGLE FORM CREATED SUCCESSFULLY!');
  Logger.log('Edit Form URL:      ' + form.getEditUrl());
  Logger.log('Shareable Live URL: ' + form.getPublishedUrl());
  Logger.log('====================================================');
}
