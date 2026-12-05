// Individual statistic metric card widget used inside the Profile screen in Smart Trip AI.
// Shows a circular colored icon, a large bold number value, and a short two-line caption
// inside a tappable white card with a soft shadow.
import 'package:flutter/material.dart';

// Stateless card widget that displays one numeric travel statistic with custom accent styling.
class StatisticCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String value;
  final Color accentColor;
  final VoidCallback? onTap;

  const StatisticCard({
    super.key,
    required this.icon,
    required this.title,
    required this.value,
    this.accentColor = const Color(0xFF2563EB),
    this.onTap,
  });

  // Builds the rounded white card containing the circular icon badge, count number, and label.
  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(20),
        // Card container styled with a subtle tinted border and elevation shadow.
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 10),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(
              color: accentColor.withValues(alpha: 0.16),
              width: 1.2,
            ),
            boxShadow: [
              BoxShadow(
                color: const Color(0xFF1A2B48).withValues(alpha: 0.05),
                blurRadius: 14,
                offset: const Offset(0, 6),
              ),
            ],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Circular pastel badge at the top holding the metric's icon.
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: accentColor.withValues(alpha: 0.12),
                  shape: BoxShape.circle,
                ),
                child: Icon(
                  icon,
                  color: accentColor,
                  size: 22,
                ),
              ),
              const SizedBox(height: 10),
              // Large bold number displaying the calculated statistic value.
              Text(
                value,
                style: const TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.w900,
                  color: Color(0xFF1A2B48),
                ),
              ),
              const SizedBox(height: 4),
              // Centered two-line title explaining what the number represents.
              Text(
                title,
                textAlign: TextAlign.center,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  color: Colors.blueGrey.shade600,
                  height: 1.2,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
