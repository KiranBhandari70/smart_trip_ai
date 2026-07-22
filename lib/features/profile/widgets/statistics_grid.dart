import 'package:flutter/material.dart';
import 'statistic_card.dart';

class StatisticsGrid extends StatelessWidget {
  const StatisticsGrid({super.key});

  @override
  Widget build(BuildContext context) {
    return const Column(
      children: [
        Row(
          children: [
            Expanded(
              child: StatisticCard(
                icon: Icons.flight_takeoff,
                title: "Trips Planned",
                value: "12",
              ),
            ),
            SizedBox(width: 15),
            Expanded(
              child: StatisticCard(
                icon: Icons.bookmark,
                title: "Saved Trips",
                value: "5",
              ),
            ),
          ],
        ),

        SizedBox(height: 15),

        Row(
          children: [
            Expanded(
              child: StatisticCard(
                icon: Icons.public,
                title: "Countries",
                value: "4",
              ),
            ),
            SizedBox(width: 15),
            Expanded(
              child: StatisticCard(
                icon: Icons.auto_awesome,
                title: "AI Plans",
                value: "18",
              ),
            ),
          ],
        ),
      ],
    );
  }
}