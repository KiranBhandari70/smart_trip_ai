/// A JSON-safe view of a trip returned by Express.
///
/// The complete payload is retained so itinerary, transport, accommodation,
/// price-source, and unknown-fee fields survive display and PDF export.
class TripModel {
  final Map<String, dynamic> data;

  TripModel.fromJson(Map<String, dynamic> json) : data = _jsonMap(json);

  Map<String, dynamic> toJson() => _jsonMap(data);

  String? get id => data['_id']?.toString();
  List<Map<String, dynamic>> get days => _maps(data['days']);
  Map<String, dynamic> get budgetBreakdown => _jsonMap(data['budgetBreakdown']);
  Map<String, dynamic> get budgetAllocation =>
      _jsonMap(data['budgetAllocation']);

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

  const GenerateTripRequest({
    required this.origin,
    required this.destination,
    required this.numberOfDays,
    required this.travelers,
    required this.budgetNpr,
    required this.interests,
    required this.season,
    this.fareType = 'normal',
  });

  Map<String, dynamic> toJson() => {
    'origin': origin.trim(),
    'destination': destination.trim(),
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
}
