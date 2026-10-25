import 'package:flutter/material.dart';
import '../presentation/itinerary_screen.dart';
import '../services/pdf_service.dart';

class ItineraryCard extends StatelessWidget {
  final Map<String, dynamic> data;

  const ItineraryCard({super.key, required this.data});

  @override
  Widget build(BuildContext context) {
    final days = data['days'] as List<dynamic>? ?? [];

    return GestureDetector(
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
            Row(
              children: [
                const Text("✨", style: TextStyle(fontSize: 22)),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    data['title']?.toString() ?? "Your Trip Itinerary",
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: Colors.indigo.shade800,
                    ),
                  ),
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
            Text(
              data['summary']?.toString() ?? "",
              style: const TextStyle(fontSize: 13, color: Colors.black54),
            ),
            if (data['budgetBreakdown'] != null) ...[
              const SizedBox(height: 12),
              _buildBudgetSummary(data['budgetBreakdown']),
            ],
            const SizedBox(height: 16),

            for (final day in days)
              if (day is Map) _buildDaySection(Map<String, dynamic>.from(day)),
            const Divider(height: 24),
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
          ],
        ),
      ),
    );
  }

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
          _budgetRow("🚗 Transport", breakdown['transport']),
          _budgetRow("🎟️ Attractions", breakdown['attractions']),
          _budgetRow("Other", breakdown['miscellaneous']),
        ],
      ),
    );
  }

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

  Widget _buildDaySection(Map<String, dynamic> dayData) {
    final activities = (dayData['activities'] is List
            ? dayData['activities'] as List
            : const [])
        .whereType<Map>()
        .map((item) => Map<String, dynamic>.from(item))
        .toList();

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
        ...activities
            .map(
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
                    if (act['attractionFeeStatus'] == 'unknown')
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
            )
            ,
      ],
    );
  }
}
