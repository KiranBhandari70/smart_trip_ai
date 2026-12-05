// Three-column travel statistics row widget for the Profile screen in Smart Trip AI.
// Displays side-by-side summary cards for Total Trips Planned, Destinations Explored,
// and Saved Trips so users can quickly view their travel activity counts.
import 'package:flutter/material.dart';
import 'statistic_card.dart';

// Stateless row widget that arranges three equal-width StatisticCard widgets horizontally.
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

  // Builds the three-card horizontal statistics row with evenly spaced gaps.
  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        // First card showing the total number of trips and chat plans created by the user.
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
        // Second card showing how many unique cities or destinations the user has explored.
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
        // Third card showing the total number of saved itineraries in the user's account.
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
