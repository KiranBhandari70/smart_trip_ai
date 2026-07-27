import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:smart_trip_ai/shared/widgets/app_logo.dart';
import 'package:smart_trip_ai/features/history/presentation/trip_history_screen.dart';
import 'package:smart_trip_ai/features/saved_trips/presentation/saved_trips_screen.dart';
import 'package:smart_trip_ai/features/trip_planning/presentation/trip_planner_screen.dart';
import 'package:smart_trip_ai/features/settings/presentation/settings_screen.dart';
import 'package:smart_trip_ai/features/profile/presentation/profile_screen.dart';
import 'package:smart_trip_ai/features/authentication/presentation/login_screen.dart';
import '../../features/authentication/providers/auth_provider.dart';
import '../../features/chat/providers/chat_provider.dart';

class AppDrawer extends StatelessWidget {
  const AppDrawer({super.key});

  @override
  Widget build(BuildContext context) {
    return Drawer(
      child: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              child: Row(
                children: [
                  const SizedBox(
                    child: AppLogo(width: 50),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          "Smart Trip AI",
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                            color: Colors.indigo,
                          ),
                        ),
                        Text(
                          "Welcome, Kiran",
                          style: TextStyle(
                            fontSize: 13,
                            color: Colors.grey.shade600,
                          ),
                        ),
                      ],
                    ),
                  )
                ],
              ),
            ),
            const Divider(),
            ListTile(
              leading: const Icon(Icons.chat_bubble_outline, color: Colors.indigo),
              title: const Text("New Chat"),
              onTap: () {
                final auth = Provider.of<AuthProvider>(context, listen: false);
                final chat = Provider.of<ChatProvider>(context, listen: false);

                if (auth.token != null) {
                  chat.resetChat(auth.token!);
                }
                Navigator.pop(context);
              },
            ),
            ListTile(
              leading: const Icon(Icons.history, color: Colors.indigo),
              title: const Text("Trip History"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const HistoryScreen()),
                );
              },
            ),
            ListTile(
              leading: const Icon(Icons.bookmark_border, color: Colors.indigo),
              title: const Text("Saved Trips"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const SavedTripsScreen()),
                );
              },
            ),
            ListTile(
              leading: const Icon(Icons.travel_explore, color: Colors.indigo),
              title: const Text("Planned Trips"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const TripPlanScreen()),
                );
              },
            ),
            ListTile(
              leading: const Icon(Icons.person_outline, color: Colors.indigo),
              title: const Text("Profile"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const ProfileScreen()),
                );
              },
            ),
            const Spacer(),
            const Divider(),
            ListTile(
              leading: const Icon(Icons.settings_outlined, color: Colors.indigo),
              title: const Text("Settings"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const SettingsScreen()),
                );
              },
            ),
            ListTile(
              leading: const Icon(Icons.logout, color: Colors.redAccent),
              title: const Text(
                "Logout",
                style: TextStyle(color: Colors.redAccent),
              ),
              onTap: () {
                Navigator.pop(context);
                Navigator.pushAndRemoveUntil(
                  context,
                  MaterialPageRoute(builder: (context) => const LoginScreen()),
                  (route) => false,
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}