import 'package:flutter/material.dart';
import '../widgets/profile_header.dart';
import '../widgets/statistics_grid.dart';
import '../widgets/section_title.dart';
import '../widgets/profile_menu_item.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
      ),

      body: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: const [
            ProfileHeader(),
            SizedBox(height: 25),
            SectionTitle(title: "Travel Statistics"),
            SizedBox(height: 15),
            StatisticsGrid(),
            SizedBox(height: 30),
            SectionTitle(title: "Account"),
            SizedBox(height: 10),

            ProfileMenuTile(
              icon: Icons.person_outline,
              title: "Edit Profile",
            ),

            ProfileMenuTile(
              icon: Icons.bookmark_outline,
              title: "Saved Trips",
            ),

            ProfileMenuTile(
              icon: Icons.history,
              title: "Travel History",
            ),

            ProfileMenuTile(
              icon: Icons.tune,
              title: "Preferences",
            ),

            ProfileMenuTile(
              icon: Icons.notifications_none,
              title: "Notifications",
            ),

            ProfileMenuTile(
              icon: Icons.lock_outline,
              title: "Privacy",
            ),

            ProfileMenuTile(
              icon: Icons.info_outline,
              title: "About Smart Trip AI",
            ),

            SizedBox(height: 30),
          ],
        ),
      ),
    );
  }
}