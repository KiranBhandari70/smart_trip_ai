// Screen that allows users to edit a trip's title, summary, and daily activities in Smart Trip AI.
// Recalculates attraction budgets, resorts daily schedules chronologically, and saves changes to the backend.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../chat/providers/chat_provider.dart';
import '../models/trip_model.dart';
import '../providers/trip_provider.dart';
import '../widgets/itinerary_map_card.dart';

// Stateful widget that opens an editable form for an existing or newly generated itinerary.
class EditItineraryScreen extends StatefulWidget {
  final Map<String, dynamic> itinerary;

  const EditItineraryScreen({super.key, required this.itinerary});

  @override
  State<EditItineraryScreen> createState() => _EditItineraryScreenState();
}

// State class managing form text controllers, local editable day copies, and save requests.
class _EditItineraryScreenState extends State<EditItineraryScreen> {
  late TextEditingController _titleController;
  late TextEditingController _summaryController;
  late List<Map<String, dynamic>> _days;
  int _nextLocalId = 1;
  bool _isSaving = false;

  // Initializes text controllers and deep-copies daily activities so edits stay local until saved.
  @override
  void initState() {
    super.initState();
    _titleController = TextEditingController(
      text: formatTripDisplayTitle(widget.itinerary, fallback: ''),
    );
    _summaryController = TextEditingController(
      text: widget.itinerary['summary']?.toString() ?? '',
    );
    // Copy each day's activities with unique local keys and preserve non-activity schedule items like meals.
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

  // Disposes text editing controllers when leaving the edit screen.
  @override
  void dispose() {
    _titleController.dispose();
    _summaryController.dispose();
    super.dispose();
  }

  // Rebuilds daily schedules, updates the budget breakdown, and saves or updates the trip on the server.
  Future<void> _handleUpdate() async {
    if (_isSaving) return;
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);
    final chatProvider = Provider.of<ChatProvider>(context, listen: false);

    // Ensure the user is still logged in before making an API call.
    if (auth.token == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Session expired. Please sign in again.")),
      );
      return;
    }

    setState(() {
      _isSaving = true;
    });

    try {
      double totalAttractionsPerPerson = 0;

      // Clean temporary keys, sum up attraction costs, and merge activities back into the daily schedule.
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
          copy.remove('_id');
          final rawCost = copy['estimatedCost'] ?? copy['estimated_cost_npr'];
          final parsedCost = rawCost is num
              ? rawCost.toDouble()
              : double.tryParse(rawCost?.toString() ?? '');
          if (parsedCost != null && parsedCost >= 0) {
            copy['estimatedCost'] = parsedCost.round();
            copy['attractionFeeStatus'] = 'priced';
            totalAttractionsPerPerson += parsedCost;
          }
          return copy;
        }).toList();

        // Keep breakfast and other meal/return events so the full timeline stays intact.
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

        // Convert each edited activity into a schedule timeline item.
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
                  'attractionId': act['attractionId'].toString(),
                if (act['category'] != null) 'category': act['category'],
                if (act['location'] != null) 'location': act['location'],
                if (act['visitDurationHours'] != null)
                  'visitDurationHours': act['visitDurationHours'],
                if (act['travelInfo'] != null) 'travelInfo': act['travelInfo'],
                if (act['estimatedCost'] != null)
                  'estimatedCost': act['estimatedCost'],
                if (act['attractionFeeStatus'] != null)
                  'attractionFeeStatus': act['attractionFeeStatus'],
              },
            )
            .toList();

        // Sort both the activities list and combined daily timeline by start time.
        final sortedActs = sortScheduleChronologically(acts);
        final combinedSchedule = sortScheduleChronologically([
          ...breakfastItems,
          ...activitySchedule,
          ...otherMealsAndEvents,
        ]);

        return <String, dynamic>{
          'day': day['day'],
          'activities': sortedActs,
          'schedule': combinedSchedule,
        };
      }).toList();

      // Recompute the total trip budget using the updated attraction costs and traveler count.
      final travelers =
          (widget.itinerary['preferences'] is Map
                  ? widget.itinerary['preferences']['travelers']
                  : null) is num
              ? (widget.itinerary['preferences']['travelers'] as num).toInt()
              : 1;

      final existingBreakdown = widget.itinerary['budgetBreakdown'] is Map
          ? Map<String, dynamic>.from(
              widget.itinerary['budgetBreakdown'] as Map,
            )
          : <String, dynamic>{};

      num estimatedBudget =
          (widget.itinerary['estimatedBudget'] is num)
              ? widget.itinerary['estimatedBudget'] as num
              : 0;

      if (existingBreakdown.isNotEmpty) {
        final newAttractionsCost =
            (totalAttractionsPerPerson * (travelers > 0 ? travelers : 1))
                .round();
        existingBreakdown['attractions'] = newAttractionsCost;
        final recomputedTotal =
            (existingBreakdown['accommodation'] is num
                ? (existingBreakdown['accommodation'] as num)
                : 0) +
            (existingBreakdown['food'] is num
                ? (existingBreakdown['food'] as num)
                : 0) +
            (existingBreakdown['transport'] is num
                ? (existingBreakdown['transport'] as num)
                : 0) +
            newAttractionsCost +
            (existingBreakdown['miscellaneous'] is num
                ? (existingBreakdown['miscellaneous'] as num)
                : 0);
        existingBreakdown['total'] = recomputedTotal.round();
        estimatedBudget = existingBreakdown['total'] as num;
      }

      // Check whether this trip already has a saved MongoDB ID or needs to be created first.
      final rawId = widget.itinerary['_id']?.toString().trim();
      final hasValidId =
          rawId != null && rawId.isNotEmpty && rawId != 'null';

      // Assemble the request payload with edited title, summary, days, and preserved trip sections.
      final updatePayload = <String, dynamic>{
        'title': _titleController.text.trim().isEmpty
            ? formatTripDisplayTitle(
                widget.itinerary,
                fallback: 'My Trip Itinerary',
              )
            : _titleController.text.trim(),
        'summary': _summaryController.text.trim(),
        'destination': widget.itinerary['destination'],
        'travelType': widget.itinerary['travelType'],
        'totalDays': updatedDays.length,
        'days': updatedDays,
        'estimatedBudget': estimatedBudget,
        if (existingBreakdown.isNotEmpty) 'budgetBreakdown': existingBreakdown,
        if (widget.itinerary['budgetAllocation'] != null)
          'budgetAllocation': widget.itinerary['budgetAllocation'],
        if (widget.itinerary['budgetRecommendations'] != null)
          'budgetRecommendations': widget.itinerary['budgetRecommendations'],
        if (widget.itinerary['restaurants'] != null)
          'restaurants': widget.itinerary['restaurants'],
        if (widget.itinerary['preferences'] != null)
          'preferences': widget.itinerary['preferences'],
        if ((widget.itinerary['accommodation'] ??
                (widget.itinerary['aiResult'] is Map
                    ? widget.itinerary['aiResult']['accommodation']
                    : null)) !=
            null)
          'accommodation':
              widget.itinerary['accommodation'] ??
              widget.itinerary['aiResult']['accommodation'],
        if ((widget.itinerary['transportation'] ??
                (widget.itinerary['aiResult'] is Map
                    ? widget.itinerary['aiResult']['transportation']
                    : null)) !=
            null)
          'transportation':
              widget.itinerary['transportation'] ??
              widget.itinerary['aiResult']['transportation'],
      };

      // Update the existing database record or save it as a new trip if unsaved.
      final Map<String, dynamic> result;
      if (hasValidId) {
        result = await tripProvider.updateTrip(
          rawId,
          updatePayload,
          auth.token!,
        );
      } else {
        result = await tripProvider.saveGeneratedTrip(
          {...widget.itinerary, ...updatePayload},
          auth.token!,
        );
      }

      if (!mounted) return;
      // Sync the updated trip back to ChatProvider and return it to the previous screen.
      if (result['success'] == true && result['data'] is Map) {
        final serverTrip = Map<String, dynamic>.from(result['data'] as Map);
        final mergedTrip = <String, dynamic>{
          ...widget.itinerary,
          ...serverTrip,
          'title': updatePayload['title'],
          'summary': updatePayload['summary'],
          'days': updatedDays,
          'estimatedBudget': estimatedBudget,
          if (existingBreakdown.isNotEmpty)
            'budgetBreakdown': existingBreakdown,
        };
        chatProvider.updateItinerary(mergedTrip);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text("Itinerary saved & updated successfully! ✨"),
          ),
        );
        Navigator.pop(context, mergedTrip);
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              "Could not save changes: ${result['message'] ?? 'Unknown error'}",
            ),
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isSaving = false;
        });
      }
    }
  }

  // Builds the main edit screen UI with title, summary, day cards, and save buttons.
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Edit Itinerary"),
        actions: [
          // Top-right Save action button with loading spinner while saving.
          TextButton.icon(
            onPressed: _isSaving ? null : _handleUpdate,
            icon: _isSaving
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.check, color: Colors.indigo),
            label: Text(
              _isSaving ? "Saving..." : "Save",
              style: const TextStyle(
                color: Colors.indigo,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          // Editable fields for the overall trip title and summary paragraph.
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
          // Render an editable card section for each day of the trip.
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
          const SizedBox(height: 12),
          // Bottom full-width Save Changes button.
          FilledButton.icon(
            onPressed: _isSaving ? null : _handleUpdate,
            icon: const Icon(Icons.save),
            label: Text(_isSaving ? "Saving Itinerary..." : "Save Changes"),
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  // Builds an editable card for a single day listing all its activities and an Add Activity button.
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
            // Appends a new default activity entry to this day's list.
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
                    'estimatedCost': 200,
                    'attractionFeeStatus': 'priced',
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

  // Builds the form inputs for editing or deleting a single activity stop within a day.
  Widget _buildActivityEditItem(int dayIndex, int actIndex) {
    final act = _days[dayIndex]['activities'][actIndex] as Map<String, dynamic>;
    final initialCost =
        (act['estimatedCost'] ?? act['estimated_cost_npr'])?.toString() ?? '';

    return Padding(
      key: ValueKey(act['_localId'] ?? '${dayIndex}_$actIndex'),
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        children: [
          // First row: start time, end time, activity title, and delete button.
          Row(
            children: [
              SizedBox(
                width: 80,
                child: TextFormField(
                  initialValue: act['startTime']?.toString() ?? '',
                  decoration: const InputDecoration(labelText: "Start"),
                  onChanged: (val) => act['startTime'] = val,
                ),
              ),
              const SizedBox(width: 8),
              SizedBox(
                width: 80,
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
                  decoration: const InputDecoration(
                    labelText: "Activity Title",
                  ),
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
          // Second row: location name and estimated cost per person in NPR.
          Row(
            children: [
              Expanded(
                flex: 2,
                child: TextFormField(
                  initialValue: act['location']?.toString() ?? '',
                  decoration: const InputDecoration(labelText: "Location"),
                  onChanged: (val) => act['location'] = val,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                flex: 1,
                child: TextFormField(
                  initialValue: initialCost,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: "Cost (NPR)"),
                  onChanged: (val) {
                    final parsed = num.tryParse(val.trim());
                    if (parsed != null) {
                      act['estimatedCost'] = parsed;
                      act['attractionFeeStatus'] = 'priced';
                    }
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          // Third row: short description of what to do at this stop.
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
