import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../authentication/providers/auth_provider.dart';
import '../providers/trip_provider.dart';

class EditItineraryScreen extends StatefulWidget {
  final Map<String, dynamic> itinerary;

  const EditItineraryScreen({super.key, required this.itinerary});

  @override
  State<EditItineraryScreen> createState() => _EditItineraryScreenState();
}

class _EditItineraryScreenState extends State<EditItineraryScreen> {
  late TextEditingController _titleController;
  late TextEditingController _summaryController;
  late List<dynamic> _days;

  @override
  void initState() {
    super.initState();
    _titleController = TextEditingController(text: widget.itinerary['title']);
    _summaryController = TextEditingController(text: widget.itinerary['summary']);
    _days = List<dynamic>.from(widget.itinerary['days']?.map((day) => {
      'day': day['day'],
      'activities': List<dynamic>.from(day['activities']?.map((act) => Map<String, dynamic>.from(act)) ?? [])
    }) ?? []);
  }

  @override
  void dispose() {
    _titleController.dispose();
    _summaryController.dispose();
    super.dispose();
  }

  Future<void> _handleUpdate() async {
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);

    if (auth.token == null) return;

    final updatedDays = _days.map((day) {
      final rawActs = day['activities'] is List ? day['activities'] as List : [];
      final acts = rawActs.whereType<Map>().map((act) => Map<String, dynamic>.from(act)).toList();
      return {
        'day': day['day'],
        'activities': acts,
        'schedule': acts.map((act) => {
          'startTime': act['startTime'] ?? '09:00 AM',
          'endTime': act['endTime'] ?? '11:00 AM',
          'title': act['title'] ?? 'Activity',
          'description': act['description'] ?? '',
          'kind': 'activity',
        }).toList(),
      };
    }).toList();

    final updatedData = {
      ...widget.itinerary,
      'title': _titleController.text.trim(),
      'summary': _summaryController.text.trim(),
      'days': updatedDays,
    };

    final result = await tripProvider.updateTrip(widget.itinerary['_id'], updatedData, auth.token!);

    if (mounted) {
      if (result['success'] == true) {
        Navigator.pop(context, result['data']);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Itinerary updated successfully! ✨")),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text("Update failed: ${result['message']}")),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Edit Itinerary"),
        actions: [
          IconButton(
            icon: const Icon(Icons.check),
            onPressed: _handleUpdate,
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          TextField(
            controller: _titleController,
            decoration: const InputDecoration(
              labelText: "Trip Title",
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 20),
          TextField(
            controller: _summaryController,
            maxLines: 3,
            decoration: const InputDecoration(
              labelText: "Summary",
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 30),
          const Text(
            "Days & Activities",
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.indigo),
          ),
          const SizedBox(height: 10),
          for (int i = 0; i < _days.length; i++) _buildDayEditSection(i),
        ],
      ),
    );
  }

  Widget _buildDayEditSection(int dayIndex) {
    final day = _days[dayIndex];
    final activities = day['activities'] as List<dynamic>;

    return Card(
      margin: const EdgeInsets.only(bottom: 16),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text("Day ${day['day']}", style: const TextStyle(fontWeight: FontWeight.bold)),
            const Divider(),
            for (int j = 0; j < activities.length; j++) _buildActivityEditItem(dayIndex, j),
            TextButton.icon(
              onPressed: () {
                setState(() {
                  activities.add({
                    'startTime': '09:00 AM',
                    'title': 'New Activity',
                    'description': '',
                  });
                });
              },
              icon: const Icon(Icons.add),
              label: const Text("Add Activity"),
            )
          ],
        ),
      ),
    );
  }

  Widget _buildActivityEditItem(int dayIndex, int actIndex) {
    final act = _days[dayIndex]['activities'][actIndex];

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        children: [
          Row(
            children: [
              SizedBox(
                width: 80,
                child: TextFormField(
                  initialValue: act['startTime']?.toString() ?? '',
                  decoration: const InputDecoration(hintText: "Time"),
                  onChanged: (val) => act['startTime'] = val,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: TextFormField(
                  initialValue: act['title']?.toString() ?? '',
                  decoration: const InputDecoration(hintText: "Activity Title"),
                  onChanged: (val) => act['title'] = val,
                ),
              ),
              IconButton(
                icon: const Icon(Icons.delete, size: 20, color: Colors.red),
                onPressed: () {
                  setState(() {
                    _days[dayIndex]['activities'].removeAt(actIndex);
                  });
                },
              )
            ],
          ),
          TextFormField(
            initialValue: act['description']?.toString() ?? '',
            decoration: const InputDecoration(hintText: "Description"),
            maxLines: 2,
            onChanged: (val) => act['description'] = val,
          ),
        ],
      ),
    );
  }
}
