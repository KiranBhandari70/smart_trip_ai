// Saved Trips screen for the Smart Trip AI Flutter app.
// Fetches and displays all travel itineraries saved by the logged-in user,
// allowing them to view full trip cards or delete unwanted itineraries with confirmation.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../authentication/providers/auth_provider.dart';
import '../itinerary/models/trip_model.dart';
import '../itinerary/providers/trip_provider.dart';
import '../itinerary/widgets/itinerary_card.dart';

// Stateful screen widget that lists the user's saved travel itineraries.
class SavedTripsScreen extends StatefulWidget {
  const SavedTripsScreen({super.key});

  @override
  State<SavedTripsScreen> createState() => _SavedTripsScreenState();
}

// State class that loads saved trips from the backend and handles trip deletion dialogs.
class _SavedTripsScreenState extends State<SavedTripsScreen> {
  // Trigger loading of saved trips right after the screen finishes its initial build.
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadTrips();
    });
  }

  // Fetches the logged-in user's saved trips from the server via TripProvider.
  Future<void> _loadTrips() async {
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);
    if (auth.token != null) {
      await tripProvider.fetchUserTrips(auth.token!);
    }
  }

  // Opens a confirmation dialog before permanently deleting a saved trip from the database.
  Future<void> _confirmDelete(Map<String, dynamic> trip) async {
    final tripId = trip['_id']?.toString();
    if (tripId == null) return;
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);
    if (auth.token == null) return;

    // Ask the user to confirm whether they really want to remove this saved itinerary.
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete Saved Trip'),
        content: Text(
          'Remove "${formatTripDisplayTitle(trip, fallback: 'this itinerary')}" from your saved trips?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text(
              'Delete',
              style: TextStyle(color: Colors.redAccent),
            ),
          ),
        ],
      ),
    );

    // If confirmed, call TripProvider to delete the trip and show a status SnackBar.
    if (confirmed == true && mounted) {
      final result = await tripProvider.deleteTrip(tripId, auth.token!);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              result['success'] == true
                  ? 'Trip deleted.'
                  : (result['message']?.toString() ?? 'Failed to delete trip.'),
            ),
          ),
        );
      }
    }
  }

  // Builds the Saved Trips screen with loading, empty/error retry state, or scrollable trip cards.
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Your Saved Trips"), centerTitle: true),
      body: Consumer<TripProvider>(
        builder: (context, provider, child) {
          // Display a progress spinner while the user's trips are loading.
          if (provider.isLoading) {
            return const Center(child: CircularProgressIndicator());
          }

          // Show an empty state or network error message with a retry button when no trips exist.
          if (provider.userTrips.isEmpty) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    provider.errorMessage == null
                        ? Icons.map_outlined
                        : Icons.cloud_off,
                    size: 64,
                    color: Colors.grey.shade400,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    provider.errorMessage ??
                        "No saved trips yet. Start planning a trip!",
                  ),
                  if (provider.errorMessage != null) ...[
                    const SizedBox(height: 12),
                    OutlinedButton.icon(
                      onPressed: _loadTrips,
                      icon: const Icon(Icons.refresh),
                      label: const Text('Try again'),
                    ),
                  ],
                ],
              ),
            );
          }

          // Render a scrollable list of saved itinerary cards, each paired with a Remove Trip button.
          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: provider.userTrips.length,
            itemBuilder: (context, index) {
              final rawTrip = provider.userTrips[index];
              final trip = rawTrip is Map
                  ? Map<String, dynamic>.from(rawTrip)
                  : <String, dynamic>{};
              return Padding(
                padding: const EdgeInsets.only(bottom: 16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    // Show the delete button above the card if the trip has a valid database ID.
                    if (trip['_id'] != null)
                      TextButton.icon(
                        onPressed: () => _confirmDelete(trip),
                        icon: const Icon(
                          Icons.delete_outline,
                          size: 18,
                          color: Colors.redAccent,
                        ),
                        label: const Text(
                          'Remove Trip',
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.redAccent,
                          ),
                        ),
                      ),
                    // Reusable card displaying the full day-by-day itinerary details and actions.
                    ItineraryCard(data: trip),
                  ],
                ),
              );
            },
          );
        },
      ),
    );
  }
}
