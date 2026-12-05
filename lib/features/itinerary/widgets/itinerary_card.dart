// Interactive summary card widget used to preview a generated trip itinerary in chat or lists.
// Displays title, edit and PDF buttons, budget breakdown, transport/hotel highlights, daily schedule, and compact map.

import 'package:flutter/material.dart';
import '../models/trip_model.dart';
import '../presentation/edit_itinerary_screen.dart';
import '../presentation/itinerary_screen.dart';
import '../services/pdf_service.dart';
import 'itinerary_map_card.dart';

// Stateless card widget that previews an itinerary and opens ItineraryDetailScreen when tapped.
class ItineraryCard extends StatelessWidget {
  final Map<String, dynamic> data;

  const ItineraryCard({super.key, required this.data});

  // Builds the full itinerary preview card with action buttons, cost summary, daily timeline, and compact map.
  @override
  Widget build(BuildContext context) {
    final days = data['days'] as List<dynamic>? ?? [];

    return GestureDetector(
      // Open the full ItineraryDetailScreen when the user taps anywhere on the card.
      onTap: () {
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => ItineraryDetailScreen(itinerary: data),
          ),
        );
      },
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.9),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: Colors.indigo.shade100, width: 1.5),
          boxShadow: const [
            BoxShadow(
              color: Colors.black12,
              blurRadius: 10,
              offset: Offset(0, 4),
            ),
          ],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Header row with trip title, Edit button, and PDF export button.
            Row(
              children: [
                const Text("✨", style: TextStyle(fontSize: 22)),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    formatTripDisplayTitle(
                      data,
                      fallback: "Your Trip Itinerary",
                    ),
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: Colors.indigo.shade800,
                    ),
                  ),
                ),
                IconButton(
                  tooltip: 'Edit Itinerary',
                  icon: const Icon(Icons.edit_outlined, color: Colors.indigo),
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) =>
                            EditItineraryScreen(itinerary: data),
                      ),
                    );
                  },
                ),
                ElevatedButton.icon(
                  onPressed: () async {
                    await PdfService.saveTripPdf(context, data);
                  },
                  icon: const Icon(Icons.download),
                  label: const Text("PDF"),
                ),
              ],
            ),

            const Divider(height: 20),
            // Short overview summary and optional budget, transport, stay, and budget intelligence previews.
            Text(
              data['summary']?.toString() ?? "",
              style: const TextStyle(fontSize: 13, color: Colors.black54),
            ),
            if (data['budgetBreakdown'] != null) ...[
              const SizedBox(height: 12),
              _buildBudgetSummary(
                Map<String, dynamic>.from(data['budgetBreakdown'] as Map),
              ),
            ],
            _buildTransportAndStay(),
            _buildBudgetIntelligencePreview(),
            const SizedBox(height: 16),

            // Render each planned day's chronologically sorted schedule or activities.
            for (final day in days)
              if (day is Map) _buildDaySection(Map<String, dynamic>.from(day)),
            const Divider(height: 24),
            // Footer row displaying the total estimated NPR budget and a compact OpenStreetMap preview.
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  "Estimated Total:",
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.bold,
                    color: Colors.indigo.shade900,
                  ),
                ),
                Text(
                  "NPR ${data['estimatedBudget'] ?? 'N/A'}",
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w900,
                    color: Colors.teal.shade800,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            ItineraryMapCard(itinerary: data, compact: true),
          ],
        ),
      ),
    );
  }

  // Builds a compact teal callout box showing top AI budget upgrade and money-saving tips.
  Widget _buildBudgetIntelligencePreview() {
    final rawRecs =
        data['budgetRecommendations'] ??
        (data['aiResult'] is Map
            ? data['aiResult']['budget_recommendations']
            : null);
    if (rawRecs is! Map) return const SizedBox.shrink();
    final upgrades = rawRecs['upgrade_options'] is List
        ? (rawRecs['upgrade_options'] as List).whereType<Map>().toList()
        : const <Map>[];
    final savers = rawRecs['cheaper_alternatives'] is List
        ? (rawRecs['cheaper_alternatives'] as List).whereType<Map>().toList()
        : const <Map>[];

    if (upgrades.isEmpty && savers.isEmpty) return const SizedBox.shrink();

    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: Colors.teal.shade50,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '💡 Budget Intelligence',
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.bold,
                color: Colors.teal.shade900,
              ),
            ),
            if (upgrades.isNotEmpty) ...[
              const SizedBox(height: 4),
              Text(
                '• ${upgrades.first['message'] ?? upgrades.first['title'] ?? ''}',
                style: const TextStyle(fontSize: 11, color: Colors.black87),
              ),
            ],
            if (savers.isNotEmpty) ...[
              const SizedBox(height: 4),
              Text(
                '• ${savers.first['message'] ?? savers.first['title'] ?? ''}',
                style: const TextStyle(fontSize: 11, color: Colors.black87),
              ),
            ],
          ],
        ),
      ),
    );
  }

  // Builds a compact banner summarizing intercity transport fare/route and the recommended hotel.
  Widget _buildTransportAndStay() {
    final aiResult = data['aiResult'];
    final transport =
        data['transportation'] ??
        (aiResult is Map ? aiResult['transportation'] : null);
    final hotel =
        data['accommodation'] ??
        data['hotel'] ??
        (aiResult is Map ? aiResult['accommodation'] : null);
    if (transport is! Map && hotel is! Map) return const SizedBox.shrink();
    String? fare;
    String? route;
    String? transportType;
    // Format transport route and per-traveler fare text when transport details exist.
    if (transport is Map) {
      final amount = transport['total_fare_npr'] ?? transport['fare_npr'];
      final apiFare = transport['fare_amount'];
      if (amount != null) {
        fare = 'NPR $amount per traveler';
      } else if (apiFare != null) {
        fare =
            '$apiFare ${transport['fare_currency'] ?? ''} (not converted to NPR)';
      } else {
        fare = 'fare unavailable';
      }
      final from = transport['origin'];
      final to = transport['destination'];
      if (from != null || to != null) route = '${from ?? '?'} → ${to ?? '?'}';
      transportType = transport['transport_type']?.toString();
    }
    final hotelName = hotel is Map ? hotel['hotel_name']?.toString() : null;
    final roomName = hotel is Map ? hotel['room_name']?.toString() : null;
    final hotelNightPrice = hotel is Map ? hotel['price_per_night_npr'] : null;
    if (fare == null &&
        route == null &&
        transportType == null &&
        hotelName == null) {
      return const SizedBox.shrink();
    }
    final prettyType = transportType
        ?.replaceAll('_', ' ')
        .split(' ')
        .where((p) => p.isNotEmpty)
        .map((p) => p[0].toUpperCase() + p.substring(1))
        .join(' ');
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: Colors.indigo.shade50,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (prettyType != null || route != null || fare != null)
              Text(
                '🚍 ${prettyType ?? 'Transport'}${route == null ? '' : ' · $route'}${fare == null ? '' : ' · $fare'}',
                style: const TextStyle(fontSize: 11),
              ),
            if (hotelName != null)
              Text(
                '🏨 $hotelName${roomName == null || roomName.isEmpty ? '' : ' · $roomName'}${hotelNightPrice == null ? '' : ' · NPR $hotelNightPrice/night'}',
                style: const TextStyle(fontSize: 11),
              ),
          ],
        ),
      ),
    );
  }

  // Builds the shaded box listing estimated costs for hotel, food, transport, attractions, and misc.
  Widget _buildBudgetSummary(Map<String, dynamic> breakdown) {
    return Container(
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(
        color: Colors.indigo.shade50,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        children: [
          _budgetRow("🏨 Hotel", breakdown['accommodation']),
          _budgetRow("🍕 Food", breakdown['food']),
          _budgetRow(
            "🚗 Transport",
            _transportFareUnavailable ? "Not priced" : breakdown['transport'],
          ),
          _budgetRow("🎟️ Attractions", breakdown['attractions']),
          _budgetRow("Other", breakdown['miscellaneous']),
        ],
      ),
    );
  }

  // Checks whether the AI transport result lacks a valid NPR fare.
  bool get _transportFareUnavailable {
    final aiResult = data['aiResult'];
    final transport = aiResult is Map ? aiResult['transportation'] : null;
    return transport is Map && transport['total_fare_npr'] == null;
  }

  // Renders a single compact label-and-amount row inside the budget summary box.
  Widget _budgetRow(String label, dynamic value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: const TextStyle(fontSize: 11, color: Colors.indigo),
          ),
          Text(
            value?.toString() ?? "-",
            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold),
          ),
        ],
      ),
    );
  }

  // Builds a single day's heading and chronologically ordered list of schedule items or activities.
  Widget _buildDaySection(Map<String, dynamic> dayData) {
    final activities = sortScheduleChronologically(
      (dayData['activities'] is List
              ? dayData['activities'] as List
              : const [])
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .toList(),
    );
    final sortedSchedule = sortScheduleChronologically(
      (dayData['schedule'] is List
              ? dayData['schedule'] as List
              : const [])
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .toList(),
    );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Text(
            "Day ${dayData['day']}",
            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
          ),
        ),
        // Prefer the full timed schedule if present, otherwise render the activities list directly.
        if (sortedSchedule.isNotEmpty)
          ...sortedSchedule.map((event) {
            return Padding(
              padding: const EdgeInsets.only(left: 8, bottom: 7),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    width: 72,
                    child: Text(
                      event['startTime']?.toString() ?? '',
                      style: const TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${event['title'] ?? ''}${event['kind'] == 'activity' && event['estimatedCost'] != null ? ' · NPR ${event['estimatedCost']}' : ''}',
                          style: const TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        if (event['endTime'] != null)
                          Text(
                            '${event['suggestedTime'] == true ? 'Suggested time · ' : 'Until '}${event['endTime']}',
                            style: const TextStyle(
                              fontSize: 10,
                              color: Colors.black54,
                            ),
                          ),
                        if (event['description'] != null &&
                            event['description'].toString().isNotEmpty)
                          Text(
                            event['description'].toString(),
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
            );
          })
        else
          ...activities.map(
            (act) => Padding(
              padding: const EdgeInsets.only(left: 8, bottom: 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.circle, size: 8, color: Colors.indigo),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          "${act['startTime']?.toString() ?? ''}${act['endTime'] == null ? '' : '–${act['endTime']}'} - ${act['title']?.toString() ?? ''}",
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                  Padding(
                    padding: const EdgeInsets.only(left: 16),
                    child: Text(
                      act['description']?.toString() ?? "",
                      style: const TextStyle(
                        fontSize: 12,
                        color: Colors.black54,
                      ),
                    ),
                  ),
                  if (act['travelInfo'] != null)
                    Padding(
                      padding: const EdgeInsets.only(left: 16, top: 4),
                      child: Text(
                        "🚕 ${act['travelInfo']}",
                        style: const TextStyle(
                          fontSize: 10,
                          fontStyle: FontStyle.italic,
                          color: Colors.teal,
                        ),
                      ),
                    ),
                  if ((act['estimatedCost'] ?? act['estimated_cost_npr']) != null)
                    Padding(
                      padding: const EdgeInsets.only(left: 16, top: 3),
                      child: Text(
                        '🎟️ NPR ${act['estimatedCost'] ?? act['estimated_cost_npr']} / person',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: Colors.teal.shade800,
                        ),
                      ),
                    )
                  else if (act['attractionFeeStatus'] == 'unknown')
                    const Padding(
                      padding: EdgeInsets.only(left: 16, top: 3),
                      child: Text(
                        'Entry fee unknown',
                        style: TextStyle(
                          fontSize: 11,
                          color: Colors.deepOrange,
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}
