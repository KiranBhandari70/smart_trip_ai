import 'package:flutter/material.dart';
import '../../../shared/widgets/app_background.dart';

class ItineraryDetailScreen extends StatelessWidget {
  final Map<String, dynamic> itinerary;

  const ItineraryDetailScreen({super.key, required this.itinerary});

  @override
  Widget build(BuildContext context) {
    final days = itinerary['days'] as List<dynamic>? ?? [];

    return Scaffold(
      appBar: AppBar(
        title: Text(itinerary['title'] ?? "Trip Itinerary"),
        backgroundColor: Colors.transparent,
        elevation: 0,
        foregroundColor: Colors.indigo,
      ),
      extendBodyBehindAppBar: true,
      body: AppBackground(
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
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
                        style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(height: 10),
                      Text(
                        itinerary['summary']?.toString() ?? "",
                        style: const TextStyle(fontSize: 14, color: Colors.black87),
                      ),
                      const Divider(height: 30),
                      _buildInfoRow(Icons.calendar_today, "Duration", "${itinerary['totalDays']} Days"),
                      const SizedBox(height: 10),
                      _buildInfoRow(Icons.account_balance_wallet, "Budget", "NPR ${itinerary['estimatedBudget']}"),
                    ],
                  ),
                ),
                const SizedBox(height: 30),
                const Text(
                  "Daily Schedule",
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.indigo),
                ),
                const SizedBox(height: 15),
                ...days.map((day) => _buildDayCard(day)).toList(),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildInfoRow(IconData icon, String label, String value) {
    return Row(
      children: [
        Icon(icon, size: 18, color: Colors.indigo),
        const SizedBox(width: 10),
        Text("$label: ", style: const TextStyle(fontWeight: FontWeight.w600)),
        Text(value),
      ],
    );
  }

  Widget _buildDayCard(Map<String, dynamic> dayData) {
    final activities = dayData['activities'] as List<dynamic>? ?? [];

    return Container(
      margin: const EdgeInsets.only(bottom: 20),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha:0.8),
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
          ...activities.map((act) => _buildActivityItem(act)).toList(),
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
                style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold),
              ),
              Container(
                width: 2,
                height: 40,
                color: Colors.indigo.withValues(alpha:0.2),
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
                  style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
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
                      const Icon(Icons.location_on, size: 12, color: Colors.redAccent),
                      const SizedBox(width: 4),
                      Text(act['location'], style: const TextStyle(fontSize: 11, color: Colors.black45)),
                    ],
                  ),
                ]
              ],
            ),
          ),
        ],
      ),
    );
  }
}
