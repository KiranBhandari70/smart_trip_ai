import 'package:flutter/material.dart';
import '../presentation/itinerary_screen.dart';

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
        color: Colors.white.withValues(alpha:0.9),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.indigo.shade100, width: 1.5),
        boxShadow: const [
          BoxShadow(
            color: Colors.black12,
            blurRadius: 10,
            offset: Offset(0, 4),
          )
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
                  if (data.containsKey('_id'))
                    const Icon(Icons.check_circle, color: Colors.teal, size: 18),
                ],
              ),

          const Divider(height: 20),
          Text(
            data['summary']?.toString() ?? "",
            style: const TextStyle(fontSize: 13, color: Colors.black54),
          ),

          const SizedBox(height: 16),
          for (var day in days) _buildDaySection(day),
          const Divider(height: 24),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                "Estimated Total:",
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: Colors.indigo.shade900),
              ),
              Text(
                "NPR ${data['estimatedBudget'] ?? 'N/A'}",
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w900, color: Colors.teal.shade800),
              ),
            ],
          ),
        ],
      ),
    ));
  }

  Widget _buildDaySection(Map<String, dynamic> dayData) {
    final activities = dayData['activities'] as List<dynamic>? ?? [];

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
        ...activities.map((act) => Padding(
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
                      "${act['startTime']?.toString() ?? ''} - ${act['title']?.toString() ?? ''}",
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                    ),
                  ),

                ],
              ),
              Padding(
                padding: const EdgeInsets.only(left: 16),
                child: Text(
                  act['description']?.toString() ?? "",
                  style: const TextStyle(fontSize: 12, color: Colors.black54),
                ),
              ),

            ],
          ),
        )).toList(),
      ],
    );
  }
}
