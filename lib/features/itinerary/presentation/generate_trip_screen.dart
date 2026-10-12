import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../shared/widgets/app_background.dart';
import '../../authentication/providers/auth_provider.dart';
import '../providers/trip_provider.dart';
import '../models/trip_model.dart';
import 'itinerary_screen.dart';

class GenerateTripScreen extends StatefulWidget {
  const GenerateTripScreen({super.key});

  @override
  State<GenerateTripScreen> createState() => _GenerateTripScreenState();
}

class _GenerateTripScreenState extends State<GenerateTripScreen> {
  final _formKey = GlobalKey<FormState>();
  final _origin = TextEditingController();
  final _destination = TextEditingController();
  final _days = TextEditingController(text: '3');
  final _travelers = TextEditingController(text: '2');
  final _budget = TextEditingController();
  final _interests = TextEditingController();
  String? _season;
  bool _submitted = false;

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

  String? _required(String? value) =>
      value == null || value.trim().isEmpty ? 'This field is required.' : null;

  String? _positiveInteger(String? value, int maximum) {
    final parsed = int.tryParse(value ?? '');
    return parsed == null || parsed < 1 || parsed > maximum
        ? 'Enter a whole number from 1 to $maximum.'
        : null;
  }

  String? _positiveAmount(String? value) {
    final parsed = double.tryParse(value ?? '');
    return parsed == null || parsed <= 0
        ? 'Enter a positive budget in NPR.'
        : null;
  }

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
    final request = GenerateTripRequest(
      origin: _origin.text,
      destination: _destination.text,
      numberOfDays: int.parse(_days.text),
      travelers: int.parse(_travelers.text),
      budgetNpr: double.parse(_budget.text),
      interests: _interests.text.split(','),
      season: _season!,
    ).toJson();
    if (request['interests'].isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter at least one interest.')),
      );
      return;
    }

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
                _field(_origin, 'Origin', validator: _required),
                _field(_destination, 'Destination', validator: _required),
                Row(
                  children: [
                    Expanded(
                      child: _field(
                        _days,
                        'Days',
                        keyboardType: TextInputType.number,
                        validator: (value) => _positiveInteger(value, 30),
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
                  items:
                      const ['spring', 'summer', 'autumn', 'winter', 'monsoon']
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
                  'Destination coordinates are resolved by the backend when available.',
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

  Widget _field(
    TextEditingController controller,
    String label, {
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
        border: const OutlineInputBorder(),
        filled: true,
        fillColor: Colors.white.withValues(alpha: .8),
      ),
    ),
  );
}
