import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../../shared/widgets/app_background.dart';
import '../../authentication/providers/auth_provider.dart';
import '../providers/trip_provider.dart';
import 'edit_itinerary_screen.dart';

class ItineraryDetailScreen extends StatefulWidget {
  final Map<String, dynamic> itinerary;

  const ItineraryDetailScreen({super.key, required this.itinerary});

  @override
  State<ItineraryDetailScreen> createState() => _ItineraryDetailScreenState();
}

class _ItineraryDetailScreenState extends State<ItineraryDetailScreen> {
  late Map<String, dynamic> _currentItinerary;

  @override
  void initState() {
    super.initState();
    _currentItinerary = Map<String, dynamic>.from(widget.itinerary);
  }

  Future<void> _handleSave() async {
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);

    if (auth.token == null) return;

    final result = await tripProvider.saveGeneratedTrip(_currentItinerary, auth.token!);

    if (mounted) {
      if (result['success'] == true) {
        setState(() {
          _currentItinerary = result['data'];
        });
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

  @override
  Widget build(BuildContext context) {
    final days = _currentItinerary['days'] as List<dynamic>? ?? [];
    final bool isSaved = _currentItinerary.containsKey('_id');

    return Scaffold(
      appBar: AppBar(
        title: Text(_currentItinerary['title'] ?? "Trip Itinerary"),
        backgroundColor: Colors.transparent,
        elevation: 0,
        foregroundColor: Colors.indigo,
        actions: [
          if (isSaved)
            IconButton(
              icon: const Icon(Icons.edit),
              onPressed: () async {
                final updated = await Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) => EditItineraryScreen(itinerary: _currentItinerary),
                  ),
                );
                if (updated != null && mounted) {
                  setState(() {
                    _currentItinerary = updated;
                  });
                }
              },
            )
          else
            TextButton.icon(
              onPressed: _handleSave,
              icon: const Icon(Icons.save, color: Colors.indigo),
              label: const Text("Save", style: TextStyle(color: Colors.indigo, fontWeight: FontWeight.bold)),
            ),
          const SizedBox(width: 10),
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
                        _currentItinerary['summary']?.toString() ?? "",
                        style: const TextStyle(fontSize: 14, color: Colors.black87),
                      ),
                      const Divider(height: 30),
                      _buildInfoRow(Icons.calendar_today, "Duration", "${_currentItinerary['totalDays'] ?? _currentItinerary['duration']?['value'] ?? '?'} Days"),
                      const SizedBox(height: 10),
                      _buildInfoRow(Icons.account_balance_wallet, "Budget", "NPR ${_currentItinerary['estimatedBudget']}"),
                      if (_currentItinerary['budgetBreakdown'] != null) ...[
                        const Divider(height: 20),
                        _buildDetailedBudget(_currentItinerary['budgetBreakdown']),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 30),
                const Text(
                  "Daily Schedule",
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.indigo),
                ),
                const SizedBox(height: 15),
                for (var day in days) _buildDayCard(day),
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

  Widget _buildDetailedBudget(Map<String, dynamic> breakdown) {
    return Column(
      children: [
        _budgetDetailRow("🏨 Accommodation", breakdown['accommodation']),
        _budgetDetailRow("🍝 Food & Dining", breakdown['food']),
        _budgetDetailRow("🚕 Local Transport", breakdown['transport']),
        _budgetDetailRow("🎟️ Activities", breakdown['activities']),
      ],
    );
  }

  Widget _budgetDetailRow(String label, dynamic value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: const TextStyle(fontSize: 13, color: Colors.indigo)),
          Text(value?.toString() ?? "-", style: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold)),
        ],
      ),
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
          for (var act in activities) _buildActivityItem(act),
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
                ],
                if (act['travelInfo'] != null) ...[
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      const Icon(Icons.directions_car, size: 12, color: Colors.teal),
                      const SizedBox(width: 4),
                      Text(act['travelInfo'], style: const TextStyle(fontSize: 11, fontStyle: FontStyle.italic, color: Colors.teal)),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}
