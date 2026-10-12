import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../authentication/providers/auth_provider.dart';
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
              final trip = provider.userTrips[index];
              return Padding(
                padding: const EdgeInsets.only(bottom: 16),
                child: ItineraryCard(data: trip),
              );
            },
          );
        },
      ),
    );
  }
}
