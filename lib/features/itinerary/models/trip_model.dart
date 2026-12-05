// Data models and title formatting helpers for trips in Smart Trip AI.
// Wraps raw backend JSON into clean Dart getters and builds trip generation request payloads.

// Formats a clean, human-readable display title for a trip itinerary.
String formatTripDisplayTitle(
  Map<dynamic, dynamic> itinerary, {
  String fallback = 'Trip Itinerary',
}) {
  // Read the raw title and destination strings from the itinerary map.
  final rawTitle = itinerary['title']?.toString().trim() ?? '';
  final destination = itinerary['destination']?.toString().trim() ?? '';
  // Check if the title uses an older auto-generated Trip_Itinerary_123 pattern.
  final legacyMatch = RegExp(
    r'^Trip_Itinerary_\d+\s*(?:\(([^)]+)\))?$',
    caseSensitive: false,
  ).firstMatch(rawTitle);

  // Convert legacy titles into a friendly "Trip to <place>" title.
  if (legacyMatch != null) {
    final extractedPlace = legacyMatch.group(1)?.trim() ?? '';
    final place = extractedPlace.isNotEmpty ? extractedPlace : destination;
    return place.isNotEmpty ? 'Trip to $place' : fallback;
  }

  // Use the custom title if available, otherwise fall back to the destination name.
  if (rawTitle.isNotEmpty) return rawTitle;
  return destination.isNotEmpty ? 'Trip to $destination' : fallback;
}

// Model class that wraps a trip itinerary JSON map and provides typed helper getters.
class TripModel {
  final Map<String, dynamic> data;

  // Parses a JSON map into a normalized TripModel instance.
  TripModel.fromJson(Map<String, dynamic> json) : data = _jsonMap(json);

  // Converts the trip data back into a clean JSON map for saving or state updates.
  Map<String, dynamic> toJson() => _jsonMap(data);

  // Returns the MongoDB document ID of the saved trip if present.
  String? get id => data['_id']?.toString();
  // Returns the selected travel style such as solo, family, or adventure.
  String get travelType =>
      (data['travelType'] ?? data['preferences']?['travel_type'] ?? 'general')
          .toString();
  // Returns the list of daily plans in the itinerary.
  List<Map<String, dynamic>> get days => _maps(data['days']);
  // Returns recommended restaurants or falls back to local food suggestions from the AI output.
  List<Map<String, dynamic>> get restaurants => _maps(
    data['restaurants'] is List && (data['restaurants'] as List).isNotEmpty
        ? data['restaurants']
        : data['aiResult']?['local_foods'],
  );
  // Returns the actual estimated cost breakdown across categories.
  Map<String, dynamic> get budgetBreakdown => _jsonMap(data['budgetBreakdown']);
  // Returns the genetic algorithm target budget allocation across categories.
  Map<String, dynamic> get budgetAllocation =>
      _jsonMap(data['budgetAllocation']);
  // Returns upgrade and money-saving tips from either saved fields or the AI result.
  Map<String, dynamic> get budgetRecommendations => _jsonMap(
    data['budgetRecommendations'] is Map &&
            (data['budgetRecommendations'] as Map).isNotEmpty
        ? data['budgetRecommendations']
        : data['aiResult']?['budget_recommendations'],
  );

  // Safely converts a dynamic list into a list of string-keyed maps.
  static List<Map<String, dynamic>> _maps(dynamic value) => value is List
      ? value.whereType<Map>().map((item) => _jsonMap(item)).toList()
      : const [];

  // Safely converts any raw map into a deeply normalized Map<String, dynamic>.
  static Map<String, dynamic> _jsonMap(dynamic value) => value is Map
      ? value.map((key, item) => MapEntry(key.toString(), _jsonValue(item)))
      : <String, dynamic>{};

  // Recursively normalizes nested maps and lists inside JSON values.
  static dynamic _jsonValue(dynamic value) {
    if (value is Map) return _jsonMap(value);
    if (value is List) return value.map(_jsonValue).toList();
    return value;
  }
}

// Request model holding user form inputs needed to generate a new AI trip itinerary.
class GenerateTripRequest {
  final String origin;
  final String destination;
  final int numberOfDays;
  final int travelers;
  final double budgetNpr;
  final List<String> interests;
  final String season;
  final String fareType;
  final String? travelType;

  // Creates an immutable request object from the Plan a Trip form fields.
  const GenerateTripRequest({
    required this.origin,
    required this.destination,
    required this.numberOfDays,
    required this.travelers,
    required this.budgetNpr,
    required this.interests,
    required this.season,
    this.fareType = 'normal',
    this.travelType,
  });

  // Converts the form fields into the JSON payload expected by the backend AI endpoint.
  Map<String, dynamic> toJson() {
    // Default blank destinations to "suggest" so the AI picks a matching place.
    final trimmedDestination = destination.trim();
    final json = <String, dynamic>{
      'origin': origin.trim(),
      'destination':
          trimmedDestination.isEmpty ? 'suggest' : trimmedDestination,
      'number_of_days': numberOfDays,
      'travelers': travelers,
      'budget': budgetNpr,
      // Clean up comma-separated interest tags and drop empty entries.
      'interests': interests
          .map((interest) => interest.trim())
          .where((interest) => interest.isNotEmpty)
          .toList(),
      'season': season,
      'fare_type': fareType,
    };
    // Include travel_type only when the user has selected one.
    if (travelType != null && travelType!.trim().isNotEmpty) {
      json['travel_type'] = travelType!.trim().toLowerCase();
    }
    return json;
  }
}
