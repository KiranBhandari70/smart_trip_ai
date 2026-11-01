import 'package:flutter/material.dart';
import 'statistic_card.dart';

class StatisticsGrid extends StatelessWidget {
  final int tripsPlannedCount;
  final int destinationsExploredCount;
  final int savedTripsCount;
  final VoidCallback? onTripsTap;
  final VoidCallback? onDestinationsTap;
  final VoidCallback? onSavedTap;

  const StatisticsGrid({
    super.key,
    this.tripsPlannedCount = 0,
    this.destinationsExploredCount = 0,
    this.savedTripsCount = 0,
    this.onTripsTap,
    this.onDestinationsTap,
    this.onSavedTap,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: StatisticCard(
            icon: Icons.flight_takeoff_rounded,
            title: "Total Trips\nPlanned",
            value: tripsPlannedCount.toString(),
            accentColor: const Color(0xFF2563EB),
            onTap: onTripsTap,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: StatisticCard(
            icon: Icons.terrain_rounded,
            title: "Destinations\nExplored",
            value: destinationsExploredCount.toString(),
            accentColor: const Color(0xFF0D9488),
            onTap: onDestinationsTap,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: StatisticCard(
            icon: Icons.bookmark_added_rounded,
            title: "Saved\nTrips",
            value: savedTripsCount.toString(),
            accentColor: const Color(0xFF4F46E5),
            onTap: onSavedTap,
          ),
        ),
      ],
    );
  }
}
