// Reusable menu tile widget used on the Traveler Profile screen in Smart Trip AI.
// Renders a rounded card row with a colored icon badge, title, optional subtitle,
// optional count/label badge, and a right arrow that runs an action when tapped.
import 'package:flutter/material.dart';

// Stateless card row representing a single tappable option in the profile menu list.
class ProfileMenuTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String? subtitle;
  final String? badgeText;
  final Color iconColor;
  final Color? textColor;
  final VoidCallback? onTap;

  const ProfileMenuTile({
    super.key,
    required this.icon,
    required this.title,
    this.subtitle,
    this.badgeText,
    this.iconColor = const Color(0xFF2563EB),
    this.textColor,
    this.onTap,
  });

  // Builds the styled menu card with ripple tap feedback, icon box, text labels, and badge.
  @override
  Widget build(BuildContext context) {
    // Use the custom text color if supplied (such as red for Delete Account), otherwise dark navy.
    final effectiveTextColor = textColor ?? const Color(0xFF1A2B48);

    // Outer white rounded card container with a soft border and subtle drop shadow.
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 5),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: Colors.blueGrey.shade100.withValues(alpha: 0.8),
        ),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF1A2B48).withValues(alpha: 0.03),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            child: Row(
              children: [
                // Left tinted rounded square holding the menu item's icon.
                Container(
                  width: 42,
                  height: 42,
                  decoration: BoxDecoration(
                    color: iconColor.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(13),
                  ),
                  child: Icon(
                    icon,
                    color: iconColor,
                    size: 21,
                  ),
                ),
                const SizedBox(width: 14),
                // Middle column showing the bold menu title and optional descriptive subtitle.
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: TextStyle(
                          fontSize: 14.5,
                          fontWeight: FontWeight.w700,
                          color: effectiveTextColor,
                        ),
                      ),
                      if (subtitle != null && subtitle!.isNotEmpty) ...[
                        const SizedBox(height: 2),
                        Text(
                          subtitle!,
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.blueGrey.shade600,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                // Optional pill badge on the right for counts (like saved trips) or tags (like AI).
                if (badgeText != null && badgeText!.isNotEmpty) ...[
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 9,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: iconColor.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Text(
                      badgeText!,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        color: iconColor,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                ],
                // Right chevron icon indicating that tapping opens another screen or sheet.
                Icon(
                  Icons.chevron_right_rounded,
                  size: 22,
                  color: Colors.blueGrey.shade400,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
