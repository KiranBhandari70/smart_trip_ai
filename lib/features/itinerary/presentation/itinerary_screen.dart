// Full-screen itinerary detail view in Smart Trip AI.
// Shows the complete AI trip summary, transport, hotel photos, budget breakdown, local food, daily schedule, and interactive map.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../../shared/widgets/app_background.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../chat/providers/chat_provider.dart';
import '../models/trip_model.dart';
import '../providers/trip_provider.dart';
import '../services/pdf_service.dart';
import '../widgets/itinerary_map_card.dart';
import 'edit_itinerary_screen.dart';
import 'generate_trip_screen.dart';

// Stateful screen displaying all details and actions for a single generated or saved trip itinerary.
class ItineraryDetailScreen extends StatefulWidget {
  final Map<String, dynamic> itinerary;

  const ItineraryDetailScreen({super.key, required this.itinerary});

  @override
  State<ItineraryDetailScreen> createState() => _ItineraryDetailScreenState();
}

// State class holding the active itinerary map and handling save, edit, PDF export, and regeneration actions.
class _ItineraryDetailScreenState extends State<ItineraryDetailScreen> {
  late Map<String, dynamic> _currentItinerary;

  // Copies the passed itinerary into mutable local state when the screen opens.
  @override
  void initState() {
    super.initState();
    _currentItinerary = Map<String, dynamic>.from(widget.itinerary);
  }

  // Cleans transient metadata and saves the current itinerary to the user's profile via TripProvider.
  Future<void> _handleSave() async {
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);
    final chatProvider = Provider.of<ChatProvider>(context, listen: false);

    if (auth.token == null) return;

    // Promote accommodation and transportation out of aiResult before stripping server/raw fields.
    final aiRes = _currentItinerary['aiResult'];
    final payload = Map<String, dynamic>.from(_currentItinerary);
    if (payload['accommodation'] == null &&
        aiRes is Map &&
        aiRes['accommodation'] != null) {
      payload['accommodation'] = aiRes['accommodation'];
    }
    if (payload['transportation'] == null &&
        aiRes is Map &&
        aiRes['transportation'] != null) {
      payload['transportation'] = aiRes['transportation'];
    }
    payload
      ..remove('aiResult')
      ..remove('createdAt')
      ..remove('updatedAt')
      ..remove('__v');

    final result = await tripProvider.saveGeneratedTrip(
      payload,
      auth.token!,
    );

    // Merge the saved trip document back into local state and notify ChatProvider.
    if (mounted) {
      if (result['success'] == true && result['data'] is Map) {
        final saved = Map<String, dynamic>.from(result['data'] as Map);
        setState(() {
          _currentItinerary = <String, dynamic>{
            ..._currentItinerary,
            ...saved,
          };
        });
        chatProvider.updateItinerary(_currentItinerary);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Trip saved to your profile! ✅")),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text("Failed to save: ${result['message']}")),
        );
      }
    }
  }

  // Extracts existing trip preferences so GenerateTripScreen can pre-fill fields for regeneration.
  Map<String, dynamic> _extractInitialPreferences() {
    final prefs = _object(_currentItinerary['preferences']);
    return {
      ...prefs,
      if (prefs['destination'] == null &&
          _currentItinerary['destination'] != null)
        'destination': _currentItinerary['destination'],
      if (prefs['number_of_days'] == null &&
          _currentItinerary['totalDays'] != null)
        'number_of_days': _currentItinerary['totalDays'],
      if (prefs['budget'] == null &&
          _currentItinerary['estimatedBudget'] != null)
        'budget': _currentItinerary['estimatedBudget'],
      if (prefs['travel_type'] == null &&
          _currentItinerary['travelType'] != null)
        'travel_type': _currentItinerary['travelType'],
    };
  }

  // Builds the full itinerary detail page with action bar, summary card, recommendations, daily schedule, and map.
  @override
  Widget build(BuildContext context) {
    final days = _currentItinerary['days'] as List<dynamic>? ?? [];
    final rawId = _currentItinerary['_id']?.toString().trim();
    final bool isSaved =
        rawId != null && rawId.isNotEmpty && rawId != 'null';
    final travelType =
    (_currentItinerary['travelType'] ??
        _currentItinerary['preferences']?['travel_type'])
        ?.toString();

    return Scaffold(
      // AppBar with Regenerate, Download PDF, Edit Itinerary, and Save Trip buttons.
      appBar: AppBar(
        title: Text(
          formatTripDisplayTitle(_currentItinerary, fallback: "Trip Itinerary"),
        ),
        backgroundColor: Colors.transparent,
        elevation: 0,
        foregroundColor: Colors.indigo,
        actions: [
          IconButton(
            tooltip: 'Modify & Regenerate',
            icon: const Icon(Icons.refresh, color: Colors.indigo),
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => GenerateTripScreen(
                    initialPreferences: _extractInitialPreferences(),
                  ),
                ),
              );
            },
          ),
          IconButton(
            tooltip: 'Download PDF',
            icon: const Icon(Icons.download, color: Colors.indigo),
            onPressed: () async {
              await PdfService.saveTripPdf(context, _currentItinerary);
            },
          ),
          IconButton(
            tooltip: 'Edit Itinerary',
            icon: const Icon(Icons.edit, color: Colors.indigo),
            onPressed: () async {
              final updated = await Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (context) =>
                      EditItineraryScreen(itinerary: _currentItinerary),
                ),
              );
              if (updated != null && mounted) {
                setState(() {
                  _currentItinerary = Map<String, dynamic>.from(
                    updated as Map,
                  );
                });
              }
            },
          ),
          TextButton.icon(
            onPressed: _handleSave,
            icon: Icon(
              isSaved ? Icons.bookmark_added : Icons.save,
              color: Colors.indigo,
              size: 18,
            ),
            label: Text(
              isSaved ? "Save" : "Save",
              style: const TextStyle(
                color: Colors.indigo,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
          const SizedBox(width: 6),
        ],
      ),
      extendBodyBehindAppBar: true,
      body: AppBackground(
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Top Trip Summary card containing overview text, transport, hotel, duration, and cost breakdown.
                Container(
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.7),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        "Trip Summary",
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 10),
                      Text(
                        _currentItinerary['summary']?.toString() ?? "",
                        style: const TextStyle(
                          fontSize: 14,
                          color: Colors.black87,
                        ),
                      ),
                      // Show intercity transport and recommended hotel sections when present.
                      if (_aiSection('transportation') != null ||
                          _aiSection('accommodation') != null) ...[
                        const Divider(height: 24),
                        if (_aiSection('transportation') != null)
                          _transportCard(_aiSection('transportation')),
                        if (_aiSection('accommodation') != null)
                          _hotelCard(_aiSection('accommodation')),
                      ],
                      const Divider(height: 30),
                      // Key trip metrics: duration, travel type, and total estimated NPR budget.
                      _buildInfoRow(
                        Icons.calendar_today,
                        "Duration",
                        "${_currentItinerary['totalDays'] ?? _currentItinerary['duration']?['value'] ?? '?'} Days",
                      ),
                      if (travelType != null && travelType.isNotEmpty) ...[
                        const SizedBox(height: 10),
                        _buildInfoRow(
                          Icons.group,
                          "Travel Type",
                          travelType[0].toUpperCase() + travelType.substring(1),
                        ),
                      ],
                      const SizedBox(height: 10),
                      _buildInfoRow(
                        Icons.account_balance_wallet,
                        "Budget",
                        _formatNpr(_currentItinerary['estimatedBudget']),
                      ),
                      // Show either the actual estimated cost breakdown or the fallback GA budget allocation.
                      if (_currentItinerary['budgetBreakdown'] is Map &&
                          (_currentItinerary['budgetBreakdown'] as Map)
                              .isNotEmpty) ...[
                        const Divider(height: 20),
                        const Align(
                          alignment: Alignment.centerLeft,
                          child: Text(
                            'Estimated Cost Breakdown',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.bold,
                              color: Colors.indigo,
                            ),
                          ),
                        ),
                        const SizedBox(height: 4),
                        _buildDetailedBudget(
                          _object(_currentItinerary['budgetBreakdown']),
                        ),
                      ] else if (_currentItinerary['budgetAllocation'] is Map &&
                          (_currentItinerary['budgetAllocation'] as Map)
                              .isNotEmpty) ...[
                        const Divider(height: 20),
                        const Align(
                          alignment: Alignment.centerLeft,
                          child: Text(
                            'GA budget allocation (not actual spending)',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.bold,
                              color: Colors.deepOrange,
                            ),
                          ),
                        ),
                        _buildDetailedBudget(
                          Map<String, dynamic>.from(
                            _currentItinerary['budgetAllocation'] as Map,
                          ),
                        ),
                      ],
                      // Warn about attractions with unknown entry fees and list price data sources.
                      if (_unpricedAttractionIds().isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Text(
                          'Entry fees are unpriced for ${_unpricedAttractionIds().length} attraction(s); they are not assumed free.',
                          style: const TextStyle(
                            fontSize: 12,
                            color: Colors.deepOrange,
                          ),
                        ),
                      ],
                      if (_priceSources().isNotEmpty) ...[
                        const SizedBox(height: 6),
                        Text(
                          'Price sources: ${_priceSources().join(', ')}',
                          style: const TextStyle(
                            fontSize: 11,
                            color: Colors.black54,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                // Optional AI budget intelligence and local food recommendation cards.
                if (_budgetRecommendations().isNotEmpty) ...[
                  const SizedBox(height: 20),
                  _buildBudgetIntelligenceCard(_budgetRecommendations()),
                ],
                if (_localFoods().isNotEmpty) ...[
                  const SizedBox(height: 20),
                  _buildLocalFoodCard(_localFoods()),
                ],
                const SizedBox(height: 30),
                // Day-by-day chronological schedule cards followed by the interactive trip map.
                const Text(
                  "Daily Schedule",
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                    color: Colors.indigo,
                  ),
                ),
                const SizedBox(height: 15),
                for (var day in days)
                  if (day is Map) _buildDayCard(_object(day)),
                const SizedBox(height: 16),
                ItineraryMapCard(itinerary: _currentItinerary),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // Returns budget upgrade and saving recommendations from top-level fields or nested AI output.
  Map<String, dynamic> _budgetRecommendations() {
    final direct = _currentItinerary['budgetRecommendations'];
    if (direct is Map && direct.isNotEmpty) return _object(direct);
    final fromAi = _aiSection('budget_recommendations');
    if (fromAi is Map && fromAi.isNotEmpty) return _object(fromAi);
    return const {};
  }

  // Returns local food and restaurant recommendations from saved fields or nested AI output.
  List<Map<String, dynamic>> _localFoods() {
    final restaurants = _currentItinerary['restaurants'];
    if (restaurants is List && restaurants.isNotEmpty) {
      return restaurants.whereType<Map>().map(_object).toList();
    }
    final fromAi = _aiSection('local_foods');
    if (fromAi is List && fromAi.isNotEmpty) {
      return fromAi.whereType<Map>().map(_object).toList();
    }
    return const [];
  }

  Widget _buildBudgetIntelligenceCard(Map<String, dynamic> recs) {
    final summary = recs['summary']?.toString() ?? '';
    final upgrades = (recs['upgrade_options'] is List
        ? recs['upgrade_options'] as List
        : const [])
        .whereType<Map>()
        .map(_object)
        .toList();
    final savers = (recs['cheaper_alternatives'] is List
        ? recs['cheaper_alternatives'] as List
        : const [])
        .whereType<Map>()
        .map(_object)
        .toList();

    if (summary.isEmpty && upgrades.isEmpty && savers.isEmpty) {
      return const SizedBox.shrink();
    }

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.85),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: Colors.teal.shade100, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.insights, color: Colors.teal.shade700, size: 22),
              const SizedBox(width: 8),
              const Expanded(
                child: Text(
                  "Budget Intelligence & Recommendations",
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: Colors.indigo,
                  ),
                ),
              ),
            ],
          ),
          if (summary.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(
              summary,
              style: const TextStyle(fontSize: 13, color: Colors.black87),
            ),
          ],
          if (upgrades.isNotEmpty) ...[
            const SizedBox(height: 14),
            Text(
              "✨ Slight Budget Upgrades for Better Experiences",
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.bold,
                color: Colors.indigo.shade800,
              ),
            ),
            const SizedBox(height: 8),
            for (final up in upgrades)
              Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: Colors.indigo.shade50.withValues(alpha: 0.6),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      up['message']?.toString() ??
                          up['title']?.toString() ??
                          '',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: Colors.black87,
                      ),
                    ),
                    if (up['description'] != null &&
                        up['description'].toString().isNotEmpty) ...[
                      const SizedBox(height: 3),
                      Text(
                        up['description'].toString(),
                        style: const TextStyle(
                          fontSize: 11,
                          color: Colors.black54,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
          ],
          if (savers.isNotEmpty) ...[
            const SizedBox(height: 10),
            Text(
              "💡 Alternative Cheaper Options",
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.bold,
                color: Colors.teal.shade800,
              ),
            ),
            const SizedBox(height: 8),
            for (final alt in savers)
              Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: Colors.teal.shade50.withValues(alpha: 0.6),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      alt['message']?.toString() ??
                          alt['title']?.toString() ??
                          '',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: Colors.black87,
                      ),
                    ),
                    if (alt['description'] != null &&
                        alt['description'].toString().isNotEmpty) ...[
                      const SizedBox(height: 3),
                      Text(
                        alt['description'].toString(),
                        style: const TextStyle(
                          fontSize: 11,
                          color: Colors.black54,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _buildLocalFoodCard(List<Map<String, dynamic>> foods) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.8),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.restaurant_menu, color: Colors.deepOrange, size: 20),
              SizedBox(width: 8),
              Text(
                "Local Food & Dining Suggestions",
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: Colors.indigo,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          for (final food in foods)
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text("🍲 ", style: TextStyle(fontSize: 15)),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(
                                (food['name'] ??
                                    food['food_name'] ??
                                    food['restaurantName'] ??
                                    'Local Specialty')
                                    .toString(),
                                style: const TextStyle(
                                  fontWeight: FontWeight.bold,
                                  fontSize: 13,
                                ),
                              ),
                            ),
                            if (food['priceRange'] != null ||
                                food['estimated_cost_npr'] != null)
                              Text(
                                (food['priceRange'] ??
                                    'NPR ${food['estimated_cost_npr']}')
                                    .toString(),
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w600,
                                  color: Colors.teal.shade800,
                                ),
                              ),
                          ],
                        ),
                        if (food['cuisine'] != null ||
                            food['food_type'] != null ||
                            food['location'] != null)
                          Text(
                            [
                              food['cuisine'] ?? food['food_type'],
                              food['location'] ?? food['address'],
                            ]
                                .where(
                                  (e) =>
                              e != null &&
                                  e.toString().trim().isNotEmpty,
                            )
                                .join(' • '),
                            style: const TextStyle(
                              fontSize: 11,
                              color: Colors.indigo,
                            ),
                          ),
                        if (food['description'] != null &&
                            food['description'].toString().isNotEmpty)
                          Text(
                            food['description'].toString(),
                            style: const TextStyle(
                              fontSize: 11,
                              color: Colors.black54,
                            ),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildInfoRow(IconData icon, String label, String value) {
    return Row(
      children: [
        Icon(icon, size: 18, color: Colors.indigo),
        const SizedBox(width: 10),
        Text("$label: ", style: const TextStyle(fontWeight: FontWeight.w600)),
        Expanded(child: Text(value)),
      ],
    );
  }

  dynamic _aiSection(String key) {
    if (_currentItinerary[key] != null) return _currentItinerary[key];
    final result = _currentItinerary['aiResult'];
    if (result is Map) return result[key];
    return null;
  }

  Map<String, dynamic> _object(dynamic value) => value is Map
      ? value.map((key, item) => MapEntry(key.toString(), item))
      : <String, dynamic>{};

  // Converts internal transport mode codes (like bus_and_mountain_jeep) into clean display labels.
  String _formatTransportType(dynamic raw) {
    final text = raw?.toString().trim() ?? '';
    if (text.isEmpty) return 'Bus';
    switch (text.toLowerCase()) {
      case 'bus':
        return 'Public / Highway Bus';
      case 'bus_and_mountain_jeep':
        return 'Highway Bus & Mountain Jeep';
      case 'local_transit':
        return 'Local Transit';
      case 'tourist_bus':
        return 'Tourist Bus';
      default:
        return text
            .replaceAll('_', ' ')
            .split(' ')
            .where((part) => part.isNotEmpty)
            .map((part) => part[0].toUpperCase() + part.substring(1))
            .join(' ');
    }
  }

  // Builds the transportation summary block showing route stops, bus class, one-way/round-trip fares, and fare source.
  Widget _transportCard(dynamic value) {
    final transport = _object(value);
    final fareNpr =
        transport['one_way_fare_per_person_npr'] ??
        transport['total_fare_npr'] ??
        transport['fare_npr'];
    final roundTripNpr = transport['round_trip_fare_per_person_npr'];
    final apiFare = transport['fare_amount'];
    final fareCurrency = transport['fare_currency']?.toString();
    final locations = transport['locations'] is List
        ? (transport['locations'] as List)
              .map((item) => item?.toString().trim() ?? '')
              .where((item) => item.isNotEmpty)
              .toList()
        : <String>[];
    final routeText = locations.length >= 2
        ? locations.join(' → ')
        : '${transport['origin'] ?? '?'} → ${transport['destination'] ?? '?'}';
    final distKm = transport['total_distance_km'];
    final priceSource = transport['price_source']?.toString().trim();
    final details = <String>[
      if (transport['transport_type'] != null)
        'Type: ${_formatTransportType(transport['transport_type'])}',
      if (transport['origin'] != null ||
          transport['destination'] != null ||
          locations.length >= 2)
        'Route: $routeText${distKm != null ? ' ($distKm km)' : ''}',
      if (transport['fare_type'] != null && transport['fare_type'] != 'transit')
        'Fare class: ${transport['fare_type'].toString().replaceAll('_', ' ')}',
      if (fareNpr != null)
        'One-way fare: ${_formatNpr(fareNpr is num ? fareNpr : num.tryParse(fareNpr.toString()))} / traveler',
      if (roundTripNpr != null &&
          fareNpr != null &&
          roundTripNpr.toString() != fareNpr.toString())
        'Round-trip fare: ${_formatNpr(roundTripNpr is num ? roundTripNpr : num.tryParse(roundTripNpr.toString()))} / traveler',
      if (priceSource != null && priceSource.isNotEmpty)
        'Source: $priceSource',
      if (fareNpr == null && apiFare != null)
        'Live transit fare: $apiFare ${fareCurrency ?? ''} per traveler (not converted to NPR)',
      if (fareNpr == null && apiFare == null)
        'Fare unavailable: no DoTM route fare or live transit fare was returned.',
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _summarySection('Transportation', details),
        if (_transportFareUnavailable)
          const Padding(
            padding: EdgeInsets.only(bottom: 8),
            child: Text(
              'Transport is excluded from the displayed trip cost because an NPR fare was not available.',
              style: TextStyle(fontSize: 11, color: Colors.deepOrange),
            ),
          ),
      ],
    );
  }

  // Checks whether the itinerary lacks an NPR transport fare so a helpful notice can be shown.
  bool get _transportFareUnavailable {
    final transport = _object(_aiSection('transportation'));
    return transport.isNotEmpty && transport['total_fare_npr'] == null;
  }

  // Builds the recommended hotel card with ratings, room details, nightly/total cost, horizontal photo gallery, and booking link.
  Widget _hotelCard(dynamic value) {
    final hotel = _object(value);
    final room = [hotel['room_name'], hotel['bed_type'], hotel['view']]
        .where((part) => part != null && part.toString().trim().isNotEmpty)
        .join(' • ');
    final starRating = hotel['star_rating'];
    final reviewRating = hotel['review_rating'];
    final ratingParts = <String>[
      if (starRating is num && starRating > 0)
        '${starRating.toStringAsFixed(starRating % 1 == 0 ? 0 : 1)}★',
      if (reviewRating is num && reviewRating > 0)
        'Review ${reviewRating.toStringAsFixed(1)}',
    ];
    final pricePerNight = hotel['price_per_night_npr'];
    final stayTotal = hotel['total_cost_npr'];
    final address = hotel['address']?.toString().trim();
    final city = hotel['city']?.toString().trim();
    final locationLine = (address != null && address.isNotEmpty)
        ? address
        : (city != null && city.isNotEmpty ? city : null);
    final priceSource = hotel['price_source']?.toString().trim();
    final details = <String>[
      if (ratingParts.isNotEmpty) 'Rating: ${ratingParts.join(' · ')}',
      if (room.isNotEmpty) 'Room: $room',
      if (hotel['capacity_per_room'] != null)
        'Sleeps ${hotel['capacity_per_room']} per room',
      if (hotel['rooms'] != null && hotel['nights'] != null)
        '${hotel['rooms']} room(s) · ${hotel['nights']} night(s)',
      if (pricePerNight != null)
        '${_formatNpr(pricePerNight is num ? pricePerNight : num.tryParse(pricePerNight.toString()))} per room/night',
      if (stayTotal != null)
        'Stay total: ${_formatNpr(stayTotal is num ? stayTotal : num.tryParse(stayTotal.toString()))}',
      if (locationLine != null) 'Address: $locationLine',
      if (hotel['avg_distance_to_attractions_km'] is num)
        'Distance: ~${(hotel['avg_distance_to_attractions_km'] as num).toStringAsFixed(1)} km avg to planned stops',
      if (priceSource != null && priceSource.isNotEmpty)
        'Source: $priceSource',
    ];
    final images = hotel['image_urls'] is List
        ? (hotel['image_urls'] as List)
        .whereType<String>()
        .where(
          (url) =>
      url.startsWith('https://') || url.startsWith('http://'),
    )
        .toList()
        : <String>[];
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            hotel['hotel_name']?.toString() ?? 'Recommended hotel',
            style: const TextStyle(
              fontWeight: FontWeight.bold,
              color: Colors.indigo,
            ),
          ),
          for (final detail in details)
            Text(
              detail,
              style: const TextStyle(fontSize: 12, color: Colors.black87),
            ),
          if (images.isEmpty)
            const Text(
              'Hotel photos are not available in the current dataset.',
              style: TextStyle(fontSize: 11, color: Colors.black54),
            ),
          if (images.isNotEmpty) ...[
            const SizedBox(height: 8),
            SizedBox(
              height: 110,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: images.length.clamp(0, 8),
                separatorBuilder: (_, _) => const SizedBox(width: 8),
                itemBuilder: (context, index) => ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: Image.network(
                    images[index],
                    width: 150,
                    fit: BoxFit.cover,
                    errorBuilder: (_, _, _) => Container(
                      width: 150,
                      color: Colors.indigo.shade50,
                      child: const Icon(Icons.hotel, color: Colors.indigo),
                    ),
                  ),
                ),
              ),
            ),
          ],
          if (hotel['hotel_url'] != null &&
              hotel['hotel_url'].toString().startsWith('http'))
            SelectableText(
              hotel['hotel_url'].toString(),
              style: const TextStyle(fontSize: 10, color: Colors.indigo),
            ),
        ],
      ),
    );
  }

  // Reusable helper widget that renders a bold indigo heading followed by bullet-style text lines.
  Widget _summarySection(String title, List<String> details) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            fontWeight: FontWeight.bold,
            color: Colors.indigo,
          ),
        ),
        for (final detail in details)
          Text(
            detail,
            style: const TextStyle(fontSize: 12, color: Colors.black87),
          ),
      ],
    ),
  );

  // Displays the itemized budget breakdown across hotel, food, transport, attraction fees, and miscellaneous spending.
  Widget _buildDetailedBudget(Map<String, dynamic> breakdown) {
    final attractionFees = breakdown['attractions'] ?? breakdown['activities'];
    final unpricedFees = _unpricedAttractionIds().isNotEmpty;
    final shownAttractionFees = unpricedFees
        ? (attractionFees is num && attractionFees > 0
        ? '${_formatNpr(attractionFees)} + unpriced fees'
        : 'Unpriced; excluded')
        : attractionFees;
    return Column(
      children: [
        _budgetDetailRow("🏨 Accommodation", breakdown['accommodation']),
        _budgetDetailRow("🍝 Food & Dining", breakdown['food']),
        _budgetDetailRow(
          _transportFareUnavailable
              ? "🚍 Transportation (not priced)"
              : "🚍 Transportation",
          _transportFareUnavailable ? "Not priced" : breakdown['transport'],
        ),
        _budgetDetailRow("🎟️ Attraction fees", shownAttractionFees),
        _budgetDetailRow("Other", breakdown['miscellaneous']),
        if (breakdown['total'] != null)
          _budgetDetailRow("Total", breakdown['total']),
      ],
    );
  }

  // Returns any attraction IDs whose entry fees were missing in the raw dataset.
  List<String> _unpricedAttractionIds() {
    final aiResult = _currentItinerary['aiResult'];
    if (aiResult is! Map) return const [];
    final sources = aiResult['price_sources'];
    final budget = aiResult['budget_optimization'];
    final budgetSources = budget is Map ? budget['price_sources'] : null;
    final ids =
        (sources is Map ? sources['unpriced_attraction_ids'] : null) ??
            (budgetSources is Map
                ? budgetSources['unpriced_attraction_ids']
                : null);
    return ids is List ? ids.map((id) => id.toString()).toList() : const [];
  }

  // Collects the unique list of data sources used for pricing and recommendations.
  List<String> _priceSources() {
    final aiResult = _currentItinerary['aiResult'];
    if (aiResult is! Map) return const [];
    final sources = aiResult['sources'];
    if (sources is Map) {
      return sources.values.map((source) => source.toString()).toSet().toList();
    }
    final priceSources = aiResult['price_sources'];
    if (priceSources is Map) {
      return priceSources.values
          .map((source) => source.toString())
          .toSet()
          .toList();
    }
    return const [];
  }

  // Renders a single left-label, right-amount row inside the budget breakdown card.
  Widget _budgetDetailRow(String label, dynamic value) {
    final displayValue = value is num
        ? _formatNpr(value)
        : value?.toString() ?? "Not available";
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: const TextStyle(fontSize: 13, color: Colors.indigo),
          ),
          Text(
            displayValue,
            style: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold),
          ),
        ],
      ),
    );
  }

  // Formats numbers into readable Nepalese Rupees with thousands commas (for example, "NPR 12,500").
  String _formatNpr(dynamic value) {
    if (value is! num) return "Not available";
    final rounded = value.round().toString();
    final formatted = rounded.replaceAllMapped(
      RegExp(r'\B(?=(\d{3})+(?!\d))'),
          (match) => ',',
    );
    return "NPR $formatted";
  }

  // Builds a card for a single day of the trip, sorting its schedule or activities in chronological order.
  Widget _buildDayCard(Map<String, dynamic> dayData) {
    final activities = sortScheduleChronologically(
      (dayData['activities'] is List
              ? dayData['activities'] as List
              : const [])
          .whereType<Map>()
          .map(_object)
          .toList(),
    );
    final schedule = sortScheduleChronologically(
      (dayData['schedule'] is List
              ? dayData['schedule'] as List<dynamic>
              : const <dynamic>[])
          .whereType<Map>()
          .map(_object)
          .toList(),
    );

    return Container(
      margin: const EdgeInsets.only(bottom: 20),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.8),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.indigo.shade50),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            "DAY ${dayData['day']}",
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w900,
              color: Colors.indigo,
            ),
          ),
          const SizedBox(height: 15),
          if (schedule.isNotEmpty)
            for (final item in schedule)
              _buildScheduleItem(item, activities)
          else
            for (var act in activities) _buildActivityItem(act),
        ],
      ),
    );
  }

  // Finds the matching activity record for a schedule timeline row by attraction ID or title.
  Map<String, dynamic>? _findMatchingActivity(
      Map<String, dynamic> scheduleItem,
      List<Map<String, dynamic>> activities,
      ) {
    final id = scheduleItem['attractionId']?.toString();
    if (id != null && id.isNotEmpty) {
      for (final act in activities) {
        if (act['attractionId']?.toString() == id) return act;
      }
    }
    final title = scheduleItem['title']?.toString().trim().toLowerCase();
    if (title != null && title.isNotEmpty) {
      for (final act in activities) {
        if (act['title']?.toString().trim().toLowerCase() == title) return act;
      }
    }
    return null;
  }

  // Renders one scheduled event (meal, break, return to hotel, or attraction stop) with time, icon, description, and cost.
  Widget _buildScheduleItem(
      Map<String, dynamic> item,
      List<Map<String, dynamic>> activities,
      ) {
    final isActivity = item['kind'] == 'activity';
    final matchedAct =
    isActivity ? _findMatchingActivity(item, activities) : null;
    final matched =
        (item['matchesRequestedInterest'] ??
            matchedAct?['matchesRequestedInterest']) ==
            true;
    final icon = switch (item['kind']) {
      'meal' => Icons.restaurant,
      'return' => Icons.hotel,
      'break' => Icons.free_breakfast,
      _ => Icons.place,
    };
    final location = item['location'] ?? matchedAct?['location'];
    final travelInfo = item['travelInfo'] ?? matchedAct?['travelInfo'];
    final visitDuration =
        item['visitDurationHours'] ?? matchedAct?['visitDurationHours'];
    final feeStatus =
        item['attractionFeeStatus'] ?? matchedAct?['attractionFeeStatus'];
    final estimatedCost =
        item['estimatedCost'] ??
            matchedAct?['estimatedCost'] ??
            item['estimated_cost_npr'] ??
            matchedAct?['estimated_cost_npr'];

    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 75,
            child: Text(
              '${item['startTime'] ?? ''}',
              style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold),
            ),
          ),
          Icon(icon, size: 17, color: isActivity ? Colors.indigo : Colors.teal),
          const SizedBox(width: 9),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        item['title']?.toString() ?? '',
                        style: const TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    if (isActivity && matched)
                      const Text(
                        'INTEREST MATCH',
                        style: TextStyle(
                          fontSize: 8,
                          color: Colors.teal,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                  ],
                ),
                if (item['endTime'] != null)
                  Text(
                    '${item['suggestedTime'] == true ? 'Suggested time · ' : 'Until '}${item['endTime']}${visitDuration != null ? ' · ${visitDuration}h' : ''}',
                    style: const TextStyle(fontSize: 10, color: Colors.black54),
                  ),
                if (item['description'] != null &&
                    item['description'].toString().isNotEmpty)
                  Text(
                    item['description'].toString(),
                    style: const TextStyle(fontSize: 11, color: Colors.black54),
                  ),
                if (location != null && location.toString().isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 2),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.location_on,
                          size: 11,
                          color: Colors.redAccent,
                        ),
                        const SizedBox(width: 4),
                        Expanded(
                          child: Text(
                            location.toString(),
                            style: const TextStyle(
                              fontSize: 10,
                              color: Colors.black54,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                if (travelInfo != null && travelInfo.toString().isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 2),
                    child: Text(
                      '🚕 $travelInfo',
                      style: const TextStyle(
                        fontSize: 10,
                        fontStyle: FontStyle.italic,
                        color: Colors.teal,
                      ),
                    ),
                  ),
                if (estimatedCost is num)
                  Padding(
                    padding: const EdgeInsets.only(top: 2),
                    child: Text(
                      '🎟️ Estimated cost: ${_formatNpr(estimatedCost)} / person',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w600,
                        color: Colors.teal.shade800,
                      ),
                    ),
                  )
                else if (feeStatus == 'unknown')
                  const Text(
                    'Entry fee unknown',
                    style: TextStyle(fontSize: 10, color: Colors.deepOrange),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildActivityItem(Map<String, dynamic> act) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Column(
            children: [
              Text(
                act['startTime']?.toString() ?? "",
                style: const TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Container(
                width: 2,
                height: 40,
                color: Colors.indigo.withValues(alpha: 0.2),
              ),
            ],
          ),
          const SizedBox(width: 15),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  act['title']?.toString() ?? "",
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                  ),
                ),
                if (act['endTime'] != null)
                  Text(
                    'Until ${act['endTime']}',
                    style: const TextStyle(fontSize: 10, color: Colors.black54),
                  ),
                if (act['visitDurationHours'] != null)
                  Text(
                    'Visit: ${act['visitDurationHours']} hours',
                    style: const TextStyle(fontSize: 10, color: Colors.black54),
                  ),
                const SizedBox(height: 4),
                Text(
                  act['description']?.toString() ?? "",
                  style: const TextStyle(fontSize: 12, color: Colors.black54),
                ),
                if (act['location'] != null) ...[
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      const Icon(
                        Icons.location_on,
                        size: 12,
                        color: Colors.redAccent,
                      ),
                      const SizedBox(width: 4),
                      Expanded(
                        child: Text(
                          act['location'].toString(),
                          style: const TextStyle(
                            fontSize: 11,
                            color: Colors.black45,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
                if (act['travelInfo'] != null) ...[
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      const Icon(
                        Icons.directions_car,
                        size: 12,
                        color: Colors.teal,
                      ),
                      const SizedBox(width: 4),
                      Expanded(
                        child: Text(
                          act['travelInfo'].toString(),
                          style: const TextStyle(
                            fontSize: 11,
                            fontStyle: FontStyle.italic,
                            color: Colors.teal,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
                if ((act['estimatedCost'] ?? act['estimated_cost_npr']) is num)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(
                      '🎟️ Estimated cost: ${_formatNpr(act['estimatedCost'] ?? act['estimated_cost_npr'])} / person',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: Colors.teal.shade800,
                      ),
                    ),
                  )
                else if (act['attractionFeeStatus'] == 'unknown')
                  const Text(
                    'Entry fee unknown',
                    style: TextStyle(fontSize: 11, color: Colors.deepOrange),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}