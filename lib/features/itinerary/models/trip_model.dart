/// Formats an itinerary title for UI display, stripping legacy `Trip_Itinerary_N`
/// download-filename prefixes while preserving user-customized titles.
String formatTripDisplayTitle(
  Map<dynamic, dynamic> itinerary, {
  String fallback = 'Trip Itinerary',
}) {
  final rawTitle = itinerary['title']?.toString().trim() ?? '';
  final destination = itinerary['destination']?.toString().trim() ?? '';
  final legacyMatch = RegExp(
    r'^Trip_Itinerary_\d+\s*(?:\(([^)]+)\))?$',
    caseSensitive: false,
  ).firstMatch(rawTitle);

  if (legacyMatch != null) {
    final extractedPlace = legacyMatch.group(1)?.trim() ?? '';
    final place = extractedPlace.isNotEmpty ? extractedPlace : destination;
    return place.isNotEmpty ? 'Trip to $place' : fallback;
  }

  if (rawTitle.isNotEmpty) return rawTitle;
  return destination.isNotEmpty ? 'Trip to $destination' : fallback;
}

/// A JSON-safe view of a trip returned by Express.
///
/// The complete payload is retained so itinerary, transport, accommodation,
/// price-source, and unknown-fee fields survive display and PDF export.
class TripModel {
  final Map<String, dynamic> data;

  TripModel.fromJson(Map<String, dynamic> json) : data = _jsonMap(json);

  Map<String, dynamic> toJson() => _jsonMap(data);

  String? get id => data['_id']?.toString();
  String get travelType =>
      (data['travelType'] ?? data['preferences']?['travel_type'] ?? 'general')
          .toString();
  List<Map<String, dynamic>> get days => _maps(data['days']);
  List<Map<String, dynamic>> get restaurants => _maps(
    data['restaurants'] is List && (data['restaurants'] as List).isNotEmpty
        ? data['restaurants']
        : data['aiResult']?['local_foods'],
  );
  Map<String, dynamic> get budgetBreakdown => _jsonMap(data['budgetBreakdown']);
  Map<String, dynamic> get budgetAllocation =>
      _jsonMap(data['budgetAllocation']);
  Map<String, dynamic> get budgetRecommendations => _jsonMap(
    data['budgetRecommendations'] is Map &&
            (data['budgetRecommendations'] as Map).isNotEmpty
        ? data['budgetRecommendations']
        : data['aiResult']?['budget_recommendations'],
  );

  static List<Map<String, dynamic>> _maps(dynamic value) => value is List
      ? value.whereType<Map>().map((item) => _jsonMap(item)).toList()
      : const [];

  static Map<String, dynamic> _jsonMap(dynamic value) => value is Map
      ? value.map((key, item) => MapEntry(key.toString(), _jsonValue(item)))
      : <String, dynamic>{};

  static dynamic _jsonValue(dynamic value) {
    if (value is Map) return _jsonMap(value);
    if (value is List) return value.map(_jsonValue).toList();
    return value;
  }
}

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

  Map<String, dynamic> toJson() {
    final trimmedDestination = destination.trim();
    final json = <String, dynamic>{
      'origin': origin.trim(),
      'destination':
          trimmedDestination.isEmpty ? 'suggest' : trimmedDestination,
      'number_of_days': numberOfDays,
      'travelers': travelers,
      'budget': budgetNpr,
      'interests': interests
          .map((interest) => interest.trim())
          .where((interest) => interest.isNotEmpty)
          .toList(),
      'season': season,
      'fare_type': fareType,
    };
    if (travelType != null && travelType!.trim().isNotEmpty) {
      json['travel_type'] = travelType!.trim().toLowerCase();
    }
    return json;
  }
}
