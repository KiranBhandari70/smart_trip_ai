import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../chat/providers/chat_provider.dart';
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
  late List<Map<String, dynamic>> _days;
  int _nextLocalId = 1;

  @override
  void initState() {
    super.initState();
    _titleController = TextEditingController(
      text: widget.itinerary['title']?.toString() ?? '',
    );
    _summaryController = TextEditingController(
      text: widget.itinerary['summary']?.toString() ?? '',
    );
    final rawDays = widget.itinerary['days'] is List
        ? widget.itinerary['days'] as List
        : const [];
    _days = rawDays.whereType<Map>().map((day) {
      final rawActs = day['activities'] is List
          ? day['activities'] as List
          : const [];
      final rawSchedule = day['schedule'] is List
          ? day['schedule'] as List
          : const [];
      return <String, dynamic>{
        'day': day['day'],
        'activities': rawActs.whereType<Map>().map((act) {
          final copy = Map<String, dynamic>.from(act);
          copy['_localId'] = _nextLocalId++;
          return copy;
        }).toList(),
        'nonActivitySchedule': rawSchedule
            .whereType<Map>()
            .where((item) => item['kind'] != null && item['kind'] != 'activity')
            .map((item) => Map<String, dynamic>.from(item))
            .toList(),
      };
    }).toList();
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
    final chatProvider = Provider.of<ChatProvider>(context, listen: false);

    if (auth.token == null) return;

    final updatedDays = _days.map((day) {
      final rawActs = day['activities'] is List
          ? day['activities'] as List
          : const [];
      final nonActivitySchedule = day['nonActivitySchedule'] is List
          ? (day['nonActivitySchedule'] as List)
                .whereType<Map>()
                .map((e) => Map<String, dynamic>.from(e))
                .toList()
          : <Map<String, dynamic>>[];

      final acts = rawActs.whereType<Map>().map((act) {
        final copy = Map<String, dynamic>.from(act);
        copy.remove('_localId');
        return copy;
      }).toList();

      final breakfastItems = nonActivitySchedule
          .where(
            (item) =>
                item['kind'] == 'meal' &&
                item['title']?.toString().toLowerCase() == 'breakfast',
          )
          .toList();
      final otherMealsAndEvents = nonActivitySchedule
          .where(
            (item) =>
                !(item['kind'] == 'meal' &&
                    item['title']?.toString().toLowerCase() == 'breakfast'),
          )
          .toList();

      final activitySchedule = acts
          .map(
            (act) => <String, dynamic>{
              'startTime': act['startTime'] ?? '09:00 AM',
              'endTime': act['endTime'] ?? '11:00 AM',
              'title': act['title'] ?? 'Activity',
              'description': act['description'] ?? '',
              'kind': 'activity',
              'matchesRequestedInterest':
                  act['matchesRequestedInterest'] ?? true,
              if (act['attractionId'] != null)
                'attractionId': act['attractionId'],
              if (act['category'] != null) 'category': act['category'],
              if (act['location'] != null) 'location': act['location'],
              if (act['visitDurationHours'] != null)
                'visitDurationHours': act['visitDurationHours'],
              if (act['travelInfo'] != null) 'travelInfo': act['travelInfo'],
              if (act['attractionFeeStatus'] != null)
                'attractionFeeStatus': act['attractionFeeStatus'],
            },
          )
          .toList();

      return <String, dynamic>{
        'day': day['day'],
        'activities': acts,
        'schedule': [
          ...breakfastItems,
          ...activitySchedule,
          ...otherMealsAndEvents,
        ],
      };
    }).toList();

    final updatedData = <String, dynamic>{
      ...widget.itinerary,
      'title': _titleController.text.trim(),
      'summary': _summaryController.text.trim(),
      'days': updatedDays,
    };

    final result = await tripProvider.updateTrip(
      widget.itinerary['_id'].toString(),
      updatedData,
      auth.token!,
    );

    if (mounted) {
      if (result['success'] == true && result['data'] is Map) {
        final savedTrip = Map<String, dynamic>.from(result['data'] as Map);
        chatProvider.updateItinerary(savedTrip);
        Navigator.pop(context, savedTrip);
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
            tooltip: 'Save Changes',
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
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: Colors.indigo,
            ),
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
            Text(
              "Day ${day['day']}",
              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
            ),
            const Divider(),
            for (int j = 0; j < activities.length; j++)
              _buildActivityEditItem(dayIndex, j),
            TextButton.icon(
              onPressed: () {
                setState(() {
                  activities.add(<String, dynamic>{
                    '_localId': _nextLocalId++,
                    'startTime': '09:00 AM',
                    'endTime': '11:00 AM',
                    'title': 'New Activity',
                    'location': widget.itinerary['destination'] ?? '',
                    'description': '',
                    'matchesRequestedInterest': true,
                  });
                });
              },
              icon: const Icon(Icons.add),
              label: const Text("Add Activity"),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildActivityEditItem(int dayIndex, int actIndex) {
    final act = _days[dayIndex]['activities'][actIndex] as Map<String, dynamic>;

    return Padding(
      key: ValueKey(act['_localId'] ?? '${dayIndex}_$actIndex'),
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        children: [
          Row(
            children: [
              SizedBox(
                width: 85,
                child: TextFormField(
                  initialValue: act['startTime']?.toString() ?? '',
                  decoration: const InputDecoration(labelText: "Start"),
                  onChanged: (val) => act['startTime'] = val,
                ),
              ),
              const SizedBox(width: 8),
              SizedBox(
                width: 85,
                child: TextFormField(
                  initialValue: act['endTime']?.toString() ?? '',
                  decoration: const InputDecoration(labelText: "End"),
                  onChanged: (val) => act['endTime'] = val,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: TextFormField(
                  initialValue: act['title']?.toString() ?? '',
                  decoration: const InputDecoration(labelText: "Activity Title"),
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
              ),
            ],
          ),
          const SizedBox(height: 6),
          TextFormField(
            initialValue: act['location']?.toString() ?? '',
            decoration: const InputDecoration(labelText: "Location"),
            onChanged: (val) => act['location'] = val,
          ),
          const SizedBox(height: 6),
          TextFormField(
            initialValue: act['description']?.toString() ?? '',
            decoration: const InputDecoration(labelText: "Description"),
            maxLines: 2,
            onChanged: (val) => act['description'] = val,
          ),
        ],
      ),
    );
  }
}
