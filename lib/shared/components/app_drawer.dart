// This widget builds the slide-out side navigation drawer accessible from the Home Dashboard.
// It lets users start a new chat, view chat history, open saved trips, visit profile settings, or log out.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:smart_trip_ai/shared/widgets/app_logo.dart';
import 'package:smart_trip_ai/features/history/trip_history_screen.dart';
import 'package:smart_trip_ai/features/saved_trips/saved_trips_screen.dart';
import 'package:smart_trip_ai/features/profile/presentation/profile_screen.dart';
import 'package:smart_trip_ai/features/authentication/presentation/login_screen.dart';
import '../../features/authentication/providers/auth_provider.dart';
import '../../features/chat/providers/chat_provider.dart';
import '../../features/itinerary/providers/trip_provider.dart';

// Stateless side drawer widget displaying user greeting and main app navigation items.
class AppDrawer extends StatelessWidget {
  const AppDrawer({super.key});

  // Builds the drawer header, navigation list tiles, and bottom logout option.
  @override
  Widget build(BuildContext context) {
    // Read the logged-in user's name from AuthProvider, defaulting to Traveler if blank.
    final auth = Provider.of<AuthProvider>(context);
    final userName = auth.user?['name']?.toString().trim();
    final welcomeName = (userName != null && userName.isNotEmpty)
        ? userName
        : 'Traveler';

    return Drawer(
      child: SafeArea(
        child: Column(
          children: [
            // Top drawer header with the Smart Trip AI logo, app title, and personalized greeting.
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              child: Row(
                children: [
                  const SizedBox(child: AppLogo(width: 50)),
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
                          "Welcome, $welcomeName",
                          style: TextStyle(
                            fontSize: 13,
                            color: Colors.grey.shade600,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const Divider(),
            // Resets the active AI chat conversation and closes the drawer.
            ListTile(
              leading: const Icon(
                Icons.chat_bubble_outline,
                color: Colors.indigo,
              ),
              title: const Text("New Chat"),
              onTap: () {
                final chat = Provider.of<ChatProvider>(context, listen: false);
                if (auth.token != null) {
                  chat.resetChat(auth.token!);
                }
                Navigator.pop(context);
              },
            ),
            // Opens HistoryScreen so the user can browse and resume past AI chat sessions.
            ListTile(
              leading: const Icon(Icons.history, color: Colors.indigo),
              title: const Text("Chat History"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) => const HistoryScreen(),
                  ),
                );
              },
            ),
            // Opens SavedTripsScreen to view, edit, export, or delete saved trip itineraries.
            ListTile(
              leading: const Icon(Icons.bookmark_border, color: Colors.indigo),
              title: const Text("Saved Trips"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) => const SavedTripsScreen(),
                  ),
                );
              },
            ),
            // Opens ProfileScreen for account settings, password updates, and biometric toggle.
            ListTile(
              leading: const Icon(Icons.person_outline, color: Colors.indigo),
              title: const Text("Profile"),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) => const ProfileScreen(),
                  ),
                );
              },
            ),
            const Spacer(),
            const Divider(),
            // Clears the user's login, chat, and trip state and resets navigation back to LoginScreen.
            ListTile(
              leading: const Icon(Icons.logout, color: Colors.redAccent),
              title: const Text(
                "Logout",
                style: TextStyle(color: Colors.redAccent),
              ),
              onTap: () async {
                final navigator = Navigator.of(context);
                final authProvider = Provider.of<AuthProvider>(
                  context,
                  listen: false,
                );
                final chatProvider = Provider.of<ChatProvider>(
                  context,
                  listen: false,
                );
                final tripProvider = Provider.of<TripProvider>(
                  context,
                  listen: false,
                );
                chatProvider.clearState();
                tripProvider.clearState();
                await authProvider.logout();
                navigator.pushAndRemoveUntil(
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
