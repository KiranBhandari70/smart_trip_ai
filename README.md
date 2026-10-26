# smart_trip_ai

Smart Trip AI is an AI based travel itinerary planning application which solves the complexity of decision-making in modern travelling while being conscious about user budget. Most travelers rely on multiple platforms just to complete a single destination, accommodation and plan the activities for the whole Trip. The use of multiple platforms results in ineffective decision making and poor travel itineraries ruining the trip journey. Students, first-time tourists, and budget-travelers mostly face these challenges. The aim of Smart Trip AI is to provide a single platform to generate a personalized travel itinerary while being aware of user preferences and budget. Smart Trip AI used AI-based recommendation techniques to analyze travel budgets, travel interest, destination types, duration, and activities. Based on these inputs, Smart Trip AI generates an itinerary for the whole duration of trip including the accommodation, planning the activities and must visit nearby places while being aware of user’s budget. By integrating multiple components relating to travelling, this application reduces manual effort and time and enhances the overall experience of trip. The expected result of this application is to enhance the travel planning and experience by generating editable travel itinerary within user’s budget option. Smart Trip AI reduces the burden of travel plans by recommending the best option that is suitable for the user. Overall, the system shows that the use of Artificial Intelligence in travel planning can help to improve the best experience and options on a trip for budget travelers.

## Getting Started

This project is a starting point for a Flutter application.

A few resources to get you started if this is your first Flutter project:

- [Learn Flutter](https://docs.flutter.dev/get-started/learn-flutter)
- [Write your first Flutter app](https://docs.flutter.dev/get-started/codelab)
- [Flutter learning resources](https://docs.flutter.dev/reference/learning-resources)

For help getting started with Flutter development, view the
[online documentation](https://docs.flutter.dev/), which offers tutorials,
samples, guidance on mobile development, and a full API reference.

## Local application services

The itinerary service must be running as well as Express. From a terminal in
`ai_agent`, create its local environment once with `python -m venv .venv`, then
install the packages with `.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt`.
Always start it from that environment in a separate terminal with
`.\\.venv\\Scripts\\python.exe -u -m http_service` (do not use the global
`python` alias). It listens on
`127.0.0.1:8001` by default. Start Express from `backend` with
`npm run dev`, using the actual `PORT`, MongoDB, JWT, and Python URL values in
the backend environment. For a local backend, set `PYTHON_AI_BASE_URL` to
`http://127.0.0.1:8001` as described by `backend/.env.example`.

Run Flutter from the repository root with the Android Emulator default:

```sh
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:5000/api
```

For a physical Android device, use the development computer's reachable LAN IP
in `API_BASE_URL`. The template is in `flutter.env.example`; this setting is
the Express URL, never the Python service URL. Trip generation calls the
authenticated `POST /api/trips/generate` endpoint. Express geocodes the
destination when coordinates are not supplied.

The existing trip list and update screens use `GET /api/trips` and
`PUT /api/trips/:id`. Chat history uses the existing `/api/chat` routes. There
is no trip-detail GET or trip-regeneration endpoint, so those capabilities are
not exposed by the frontend.
