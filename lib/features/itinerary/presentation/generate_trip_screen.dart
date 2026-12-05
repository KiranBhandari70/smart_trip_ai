// Form screen where users enter preferences to generate a new AI trip itinerary in Smart Trip AI.
// Collects origin, destination, travel type, days, travelers, NPR budget, interests, and season.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../shared/widgets/app_background.dart';
import '../../authentication/providers/auth_provider.dart';
import '../providers/trip_provider.dart';
import '../models/trip_model.dart';
import 'itinerary_screen.dart';

// Stateful screen for planning a new trip or modifying and regenerating an existing trip.
class GenerateTripScreen extends StatefulWidget {
  final Map<String, dynamic>? initialPreferences;

  const GenerateTripScreen({super.key, this.initialPreferences});

  @override
  State<GenerateTripScreen> createState() => _GenerateTripScreenState();
}

// State class managing form validation, dropdown choices, and calling TripProvider.generateTrip.
class _GenerateTripScreenState extends State<GenerateTripScreen> {
  static const List<String> _travelTypes = [
    'solo',
    'family',
    'adventure',
    'couple',
    'friends',
  ];
  static const List<String> _seasons = [
    'spring',
    'summer',
    'autumn',
    'winter',
    'monsoon',
  ];

  final _formKey = GlobalKey<FormState>();
  final _origin = TextEditingController();
  final _destination = TextEditingController();
  final _days = TextEditingController(text: '3');
  final _travelers = TextEditingController(text: '2');
  final _budget = TextEditingController();
  final _interests = TextEditingController();
  String? _season;
  String _travelType = 'solo';
  bool _submitted = false;

  // Pre-fills form inputs when regenerating an existing trip with initialPreferences.
  @override
  void initState() {
    super.initState();
    final prefs = widget.initialPreferences;
    if (prefs != null) {
      if (prefs['origin'] != null) {
        _origin.text = prefs['origin'].toString();
      }
      if (prefs['destination'] != null &&
          prefs['destination'].toString().toLowerCase() != 'suggest') {
        _destination.text = prefs['destination'].toString();
      }
      if (prefs['number_of_days'] != null) {
        _days.text = prefs['number_of_days'].toString();
      }
      if (prefs['travelers'] != null) {
        _travelers.text = prefs['travelers'].toString();
      }
      if (prefs['budget'] != null) {
        _budget.text = prefs['budget'].toString();
      }
      if (prefs['interests'] is List) {
        _interests.text = (prefs['interests'] as List).join(', ');
      }
      final initialSeason = prefs['season']?.toString().toLowerCase();
      if (initialSeason != null && _seasons.contains(initialSeason)) {
        _season = initialSeason;
      }
      final initialType =
          (prefs['travel_type'] ?? prefs['travelType'])?.toString().toLowerCase();
      if (initialType != null && _travelTypes.contains(initialType)) {
        _travelType = initialType;
      }
    }
  }

  // Disposes all form text controllers when the screen closes.
  @override
  void dispose() {
    _origin.dispose();
    _destination.dispose();
    _days.dispose();
    _travelers.dispose();
    _budget.dispose();
    _interests.dispose();
    super.dispose();
  }

  // Validates that a required text field is not empty.
  String? _required(String? value) =>
      value == null || value.trim().isEmpty ? 'This field is required.' : null;

  // Validates that an input is a whole number between 1 and the allowed maximum.
  String? _positiveInteger(String? value, int maximum) {
    final parsed = int.tryParse(value ?? '');
    return parsed == null || parsed < 1 || parsed > maximum
        ? 'Enter a whole number from 1 to $maximum.'
        : null;
  }

  // Validates that the budget field contains a positive NPR number.
  String? _positiveAmount(String? value) {
    final parsed = double.tryParse(value ?? '');
    return parsed == null || parsed <= 0
        ? 'Enter a positive budget in NPR.'
        : null;
  }

  // Validates the form, sends the generation request to the AI backend, and opens the new itinerary.
  Future<void> _generate() async {
    setState(() => _submitted = true);
    if (!_formKey.currentState!.validate() || _season == null) {
      return;
    }
    final token = context.read<AuthProvider>().token;
    if (token == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Your session has expired. Please sign in again.'),
        ),
      );
      return;
    }
    // Build the structured JSON request from the user's form inputs.
    final request = GenerateTripRequest(
      origin: _origin.text,
      destination: _destination.text,
      numberOfDays: int.parse(_days.text),
      travelers: int.parse(_travelers.text),
      budgetNpr: double.parse(_budget.text),
      interests: _interests.text.split(','),
      season: _season!,
      travelType: _travelType,
    ).toJson();
    if (request['interests'].isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter at least one interest.')),
      );
      return;
    }

    // Call TripProvider to generate the trip and navigate to ItineraryDetailScreen on success.
    final result = await context.read<TripProvider>().generateTrip(
      request,
      token,
    );
    if (!mounted) return;
    if (result['success'] == true && result['data'] is Map<String, dynamic>) {
      await Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => ItineraryDetailScreen(
            itinerary: Map<String, dynamic>.from(result['data'] as Map),
          ),
        ),
      );
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            result['message']?.toString() ?? 'Trip generation failed.',
          ),
        ),
      );
    }
  }

  // Builds the scrollable Plan a Trip form UI with inputs, dropdowns, and generate button.
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Plan a Trip')),
      body: AppBackground(
        child: SafeArea(
          child: Form(
            key: _formKey,
            child: ListView(
              padding: const EdgeInsets.all(20),
              children: [
                const Text(
                  'Tell us what you have in mind',
                  style: TextStyle(
                    fontSize: 21,
                    fontWeight: FontWeight.bold,
                    color: Colors.indigo,
                  ),
                ),
                const SizedBox(height: 18),
                // Origin and optional destination text inputs.
                _field(_origin, 'Origin', validator: _required),
                _field(
                  _destination,
                  'Destination',
                  hintText: 'e.g. Pokhara (or leave blank for AI suggestion)',
                ),
                // Dropdown selector for travel style such as solo, family, or adventure.
                Padding(
                  padding: const EdgeInsets.only(bottom: 14),
                  child: DropdownButtonFormField<String>(
                    initialValue: _travelType,
                    decoration: InputDecoration(
                      labelText: 'Travel Type',
                      border: const OutlineInputBorder(),
                      filled: true,
                      fillColor: Colors.white.withValues(alpha: .8),
                    ),
                    items: _travelTypes
                        .map(
                          (type) => DropdownMenuItem(
                            value: type,
                            child: Text(
                              type[0].toUpperCase() + type.substring(1),
                            ),
                          ),
                        )
                        .toList(),
                    onChanged: (value) {
                      if (value != null) {
                        setState(() => _travelType = value);
                      }
                    },
                  ),
                ),
                // Side-by-side number fields for trip duration (up to 30 days) and traveler count.
                Row(
                  children: [
                    Expanded(
                      child: _field(
                        _days,
                        'Days',
                        keyboardType: TextInputType.number,
                        validator: (value) {
                          final parsed = int.tryParse(value ?? '');
                          if (parsed != null && parsed > 30) {
                            return 'Smart Trip AI plans short trips of up to 30 days (one month).';
                          }
                          return _positiveInteger(value, 30);
                        },
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _field(
                        _travelers,
                        'Travelers',
                        keyboardType: TextInputType.number,
                        validator: (value) => _positiveInteger(value, 20),
                      ),
                    ),
                  ],
                ),
                // Budget, comma-separated interests, and travel season fields.
                _field(
                  _budget,
                  'Total budget (NPR)',
                  keyboardType: const TextInputType.numberWithOptions(
                    decimal: true,
                  ),
                  validator: _positiveAmount,
                ),
                _field(
                  _interests,
                  'Interests (comma separated)',
                  validator: _required,
                ),
                DropdownButtonFormField<String>(
                  initialValue: _season,
                  decoration: InputDecoration(
                    labelText: 'Season',
                    errorText: _submitted && _season == null
                        ? 'Choose a season.'
                        : null,
                  ),
                  items: _seasons
                      .map(
                        (season) => DropdownMenuItem(
                          value: season,
                          child: Text(
                            season[0].toUpperCase() + season.substring(1),
                          ),
                        ),
                      )
                      .toList(),
                  onChanged: (value) => setState(() => _season = value),
                ),
                const SizedBox(height: 22),
                // Submit button that shows a loading indicator while the AI builds the itinerary.
                Consumer<TripProvider>(
                  builder: (context, provider, _) => FilledButton.icon(
                    onPressed: provider.isLoading ? null : _generate,
                    icon: provider.isLoading
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.auto_awesome),
                    label: Text(
                      provider.isLoading
                          ? 'Generating itinerary…'
                          : 'Generate itinerary',
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                const Text(
                  'Leave destination blank to let Smart Trip AI suggest the best match for your interests & budget.',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 12, color: Colors.black54),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // Reusable helper method that builds a styled TextFormField with consistent padding.
  Widget _field(
    TextEditingController controller,
    String label, {
    String? hintText,
    TextInputType? keyboardType,
    String? Function(String?)? validator,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: TextFormField(
      controller: controller,
      keyboardType: keyboardType,
      validator: validator,
      decoration: InputDecoration(
        labelText: label,
        hintText: hintText,
        border: const OutlineInputBorder(),
        filled: true,
        fillColor: Colors.white.withValues(alpha: .8),
      ),
    ),
  );
}
