import 'package:flutter/material.dart';
import '../widgets/profile_header.dart';
import '../widgets/statistics_grid.dart';
import '../widgets/section_title.dart';
import '../widgets/profile_menu_item.dart';
import 'package:provider/provider.dart';
import '../../authentication/providers/auth_provider.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
        final authProvider = Provider.of<AuthProvider>(context);

    if (authProvider.user == null) {
      return const Scaffold(
        body: Center(
          child: CircularProgressIndicator(),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ProfileHeader(user: authProvider.user!),
            const SizedBox(height: 25),

            const SectionTitle(title: "Travel Statistics"),
            const SizedBox(height: 15),

            const StatisticsGrid(),
            const SizedBox(height: 30),

            const SectionTitle(title: "Account"),
            const SizedBox(height: 10),

            const ProfileMenuTile(
              icon: Icons.person_outline,
              title: "Edit Profile",
            ),

            const ProfileMenuTile(
              icon: Icons.bookmark_outline,
              title: "Saved Trips",
            ),

            const ProfileMenuTile(
              icon: Icons.history,
              title: "Travel History",
            ),

            const ProfileMenuTile(
              icon: Icons.notifications_none,
              title: "Notifications",
            ),

            const SizedBox(height: 30),
          ],
        ),
      ),
    );
  }
}