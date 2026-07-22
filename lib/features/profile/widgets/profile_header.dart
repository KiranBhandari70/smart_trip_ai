import 'package:flutter/material.dart';

class ProfileHeader extends StatelessWidget {
  const ProfileHeader({super.key});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        // Profile Photo
        const CircleAvatar(
          radius: 55,
          backgroundColor: Color(0xFFE9EEF6),
          child: Icon(
            Icons.person_rounded,
            size: 100,
            color: Colors.black54,
          ),
        ),

        const SizedBox(height: 18),

        // Name
        const Text(
          "Kiran Bhandari",
          style: TextStyle(
            fontSize: 24,
            fontWeight: FontWeight.bold,
          ),
        ),

        const SizedBox(height: 6),

        // Email
        Text(
          "kiran@email.com",
          style: TextStyle(
            fontSize: 15,
            color: Colors.grey.shade600,
          ),
        ),

        const SizedBox(height: 8),

        // Joined Date
        Container(
          padding: const EdgeInsets.symmetric(
            horizontal: 14,
            vertical: 6,
          ),
          decoration: BoxDecoration(
            color: Colors.blue.shade50,
            borderRadius: BorderRadius.circular(20),
          ),
          child: const Text(
            "Joined January 2026",
            style: TextStyle(
              color: Colors.blue,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),

        const SizedBox(height: 25),

        // Travel Preferences
        Row(
          children: [
            Expanded(
              child: _preferenceCard(
                Icons.flight_takeoff,
                "Travel Type",
                "Adventure",
              ),
            ),

            const SizedBox(width: 15),

            Expanded(
              child: _preferenceCard(
                Icons.account_balance_wallet,
                "Budget",
                "Rs. 30K - 50K",
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _preferenceCard(
      IconData icon,
      String title,
      String value,
      ) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.grey.shade100,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Column(
        children: [
          Icon(
            icon,
            color: Colors.blue,
          ),

          const SizedBox(height: 10),

          Text(
            title,
            style: TextStyle(
              color: Colors.grey.shade600,
            ),
          ),

          const SizedBox(height: 6),

          Text(
            value,
            style: const TextStyle(
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }
}