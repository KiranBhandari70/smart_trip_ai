import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../authentication/providers/auth_provider.dart';
import '../itinerary/models/trip_model.dart';
import '../itinerary/providers/trip_provider.dart';
import '../itinerary/widgets/itinerary_card.dart';

class SavedTripsScreen extends StatefulWidget {
  const SavedTripsScreen({super.key});

  @override
  State<SavedTripsScreen> createState() => _SavedTripsScreenState();
}

class _SavedTripsScreenState extends State<SavedTripsScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadTrips();
    });
  }

  Future<void> _loadTrips() async {
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);
    if (auth.token != null) {
      await tripProvider.fetchUserTrips(auth.token!);
    }
  }

  Future<void> _confirmDelete(Map<String, dynamic> trip) async {
    final tripId = trip['_id']?.toString();
    if (tripId == null) return;
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final tripProvider = Provider.of<TripProvider>(context, listen: false);
    if (auth.token == null) return;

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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Your Saved Trips"), centerTitle: true),
      body: Consumer<TripProvider>(
        builder: (context, provider, child) {
          if (provider.isLoading) {
            return const Center(child: CircularProgressIndicator());
          }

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
