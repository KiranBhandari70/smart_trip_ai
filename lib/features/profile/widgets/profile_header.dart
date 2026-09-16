import 'package:flutter/material.dart';

class ProfileHeader extends StatelessWidget {
  final Map<String, dynamic> user;

  const ProfileHeader({
    super.key,
    required this.user,
  });

  @override
  Widget build(BuildContext context) {
    final DateTime joinedDate = DateTime.tryParse(
      user["createdAt"] ?? "",
    ) ??
        DateTime.now();

    final months = [
      "January",
      "February",
      "March",
      "April",
      "May",
      "June",
      "July",
      "August",
      "September",
      "October",
      "November",
      "December",
    ];

    return Column(
      children: [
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

        Text(
          user["name"] ?? "Unknown User",
          style: const TextStyle(
            fontSize: 24,
            fontWeight: FontWeight.bold,
          ),
        ),

        const SizedBox(height: 6),

        Text(
          user["email"] ?? "",
          style: TextStyle(
            fontSize: 15,
            color: Colors.grey.shade600,
          ),
        ),

        const SizedBox(height: 8),

        Container(
          padding: const EdgeInsets.symmetric(
            horizontal: 14,
            vertical: 6,
          ),
          decoration: BoxDecoration(
            color: Colors.blue.shade50,
            borderRadius: BorderRadius.circular(20),
          ),
          child: Text(
            "Joined ${months[joinedDate.month - 1]} ${joinedDate.year}",
            style: const TextStyle(
              color: Colors.blue,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),

        const SizedBox(height: 25),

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
          Icon(icon, color: Colors.blue),
          const SizedBox(height: 10),
          Text(
            title,
            style: TextStyle(color: Colors.grey.shade600),
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: const TextStyle(fontWeight: FontWeight.bold),
          ),
        ],
      ),
    );
  }
}