import 'package:flutter/material.dart';
import 'statistic_card.dart';

class StatisticsGrid extends StatelessWidget {
  final int tripsPlannedCount;
  final int savedTripsCount;

  const StatisticsGrid({
    super.key,
    this.tripsPlannedCount = 0,
    this.savedTripsCount = 0,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Row(
          children: [
            Expanded(
              child: StatisticCard(
                icon: Icons.flight_takeoff,
                title: "Trips Planned",
                value: tripsPlannedCount.toString(),
              ),
            ),
            const SizedBox(width: 15),
            Expanded(
              child: StatisticCard(
                icon: Icons.bookmark,
                title: "Saved Trips",
                value: savedTripsCount.toString(),
              ),
            ),
          ],
        ),
      ],
    );
  }
}
