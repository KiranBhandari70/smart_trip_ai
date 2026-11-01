import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../widgets/profile_header.dart';
import '../widgets/statistics_grid.dart';
import '../widgets/section_title.dart';
import '../widgets/profile_menu_item.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../chat/providers/chat_provider.dart';
import '../../history/trip_history_screen.dart';
import '../../itinerary/providers/trip_provider.dart';
import '../../saved_trips/saved_trips_screen.dart';
import '../../settings/settings_screen.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final auth = context.read<AuthProvider>();
      final token = auth.token;
      if (token != null) {
        context.read<TripProvider>().fetchUserTrips(token);
        context.read<ChatProvider>().fetchAllSessions(token);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final authProvider = Provider.of<AuthProvider>(context);
    final tripProvider = Provider.of<TripProvider>(context);
    final chatProvider = Provider.of<ChatProvider>(context);

    final user = authProvider.user ?? <String, dynamic>{
      'name': 'Traveler',
      'email': '',
    };

    final latestTrip = tripProvider.userTrips.isNotEmpty &&
            tripProvider.userTrips.first is Map
        ? Map<String, dynamic>.from(tripProvider.userTrips.first as Map)
        : null;

    return Scaffold(
      appBar: AppBar(title: const Text("Profile")),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ProfileHeader(user: user, latestTrip: latestTrip),
            const SizedBox(height: 25),

            const SectionTitle(title: "Travel Statistics"),
            const SizedBox(height: 15),

            StatisticsGrid(
              tripsPlannedCount: chatProvider.chatSessions.length >
                      tripProvider.userTrips.length
                  ? chatProvider.chatSessions.length
                  : tripProvider.userTrips.length,
              savedTripsCount: tripProvider.userTrips.length,
            ),
            const SizedBox(height: 30),

            const SectionTitle(title: "Account"),
            const SizedBox(height: 10),

            ProfileMenuTile(
              icon: Icons.bookmark_outline,
              title: "Saved Trips",
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => const SavedTripsScreen(),
                ),
              ),
            ),

            ProfileMenuTile(
              icon: Icons.history,
              title: "Travel History",
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => const HistoryScreen(),
                ),
              ),
            ),

            ProfileMenuTile(
              icon: Icons.settings_outlined,
              title: "Settings",
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => const SettingsScreen(),
                ),
              ),
            ),

            const SizedBox(height: 30),
          ],
        ),
      ),
    );
  }
}
