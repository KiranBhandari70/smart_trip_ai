// Top banner card widget for the Traveler Profile screen in Smart Trip AI.
// Displays the user's circular avatar (uploaded photo, network URL, Nepal preset, or initials),
// full name, email, AI travel personality badge, member join date, bio, interests, and Edit button.
import 'dart:convert';
import 'package:flutter/material.dart';

// Stateless header card widget showing the traveler's identity and personalization highlights.
class ProfileHeader extends StatelessWidget {
  final Map<String, dynamic> user;
  final Map<String, dynamic>? latestTrip;
  final String travelPersonalityLabel;
  final List<String> topInterests;
  final VoidCallback? onEditProfile;
  final VoidCallback? onAvatarTap;

  const ProfileHeader({
    super.key,
    required this.user,
    this.latestTrip,
    this.travelPersonalityLabel = "Himalayan Explorer",
    this.topInterests = const [],
    this.onEditProfile,
    this.onAvatarTap,
  });

  // Built-in Nepal-themed preset avatars with gradient colors and icons that users can select.
  static const Map<String, Map<String, dynamic>> presetAvatars = {
    'preset:everest': {
      'icon': Icons.landscape_rounded,
      'colors': [Color(0xFF1E3A8A), Color(0xFF0284C7)],
      'label': 'Everest Peak',
    },
    'preset:phewa': {
      'icon': Icons.sailing_rounded,
      'colors': [Color(0xFF0F766E), Color(0xFF14B8A6)],
      'label': 'Phewa Lake',
    },
    'preset:stupa': {
      'icon': Icons.temple_buddhist_rounded,
      'colors': [Color(0xFF9A3412), Color(0xFFF59E0B)],
      'label': 'Heritage Stupa',
    },
    'preset:rhino': {
      'icon': Icons.forest_rounded,
      'colors': [Color(0xFF166534), Color(0xFF22C55E)],
      'label': 'Chitwan Safari',
    },
    'preset:tea': {
      'icon': Icons.eco_rounded,
      'colors': [Color(0xFF3F6212), Color(0xFF84CC16)],
      'label': 'Ilam Tea Hills',
    },
  };

  // Static helper that builds a circular user avatar from base64 image data, URL, preset, or initials.
  static Widget buildUserAvatar({
    Map<String, dynamic>? user,
    double size = 40,
  }) {
    final profilePic = user?["profilePicture"]?.toString() ?? "";
    final name = user?["name"]?.toString().trim().isNotEmpty == true
        ? user!["name"].toString().trim()
        : "Traveler";

    // Decode and display a base64-encoded photo if the user uploaded a picture from their device.
    if (profilePic.startsWith('data:image')) {
      try {
        final commaIndex = profilePic.indexOf(',');
        if (commaIndex != -1) {
          final bytes = base64Decode(profilePic.substring(commaIndex + 1));
          return ClipOval(
            child: Image.memory(
              bytes,
              width: size,
              height: size,
              fit: BoxFit.cover,
              gaplessPlayback: true,
            ),
          );
        }
      } catch (_) {}
    // Load a remote profile image if a standard HTTP or HTTPS image link is stored.
    } else if (profilePic.startsWith('http://') ||
        profilePic.startsWith('https://')) {
      return ClipOval(
        child: Image.network(
          profilePic,
          width: size,
          height: size,
          fit: BoxFit.cover,
          errorBuilder: (_, _, _) => _initialsAvatarStatic(name, size),
        ),
      );
    // Render a gradient circle with a themed icon if the user chose one of the Nepal preset avatars.
    } else if (presetAvatars.containsKey(profilePic)) {
      final preset = presetAvatars[profilePic]!;
      final colors = preset['colors'] as List<Color>;
      return Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: LinearGradient(
            colors: colors,
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
        ),
        child: Icon(
          preset['icon'] as IconData,
          size: size * 0.48,
          color: Colors.white,
        ),
      );
    }
    // Fall back to a circular avatar showing the user's initials if no custom picture is set.
    return _initialsAvatarStatic(name, size);
  }

  // Builds a fallback circular gradient avatar containing up to two uppercase initials from the user's name.
  static Widget _initialsAvatarStatic(String name, double size) {
    final trimmed = name.trim();
    final initials = trimmed.isNotEmpty
        ? trimmed
              .split(RegExp(r'\s+'))
              .take(2)
              .map((part) => part.isNotEmpty ? part[0].toUpperCase() : '')
              .join()
        : 'T';
    return Container(
      width: size,
      height: size,
      decoration: const BoxDecoration(
        shape: BoxShape.circle,
        gradient: LinearGradient(
          colors: [Color(0xFF1E3A8A), Color(0xFF0D9488)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
      ),
      alignment: Alignment.center,
      child: Text(
        initials,
        style: TextStyle(
          fontSize: size * 0.35,
          fontWeight: FontWeight.w800,
          color: Colors.white,
        ),
      ),
    );
  }

  // Builds the gradient profile header card with avatar camera badge, user info, interest tags, and Edit button.
  @override
  Widget build(BuildContext context) {
    // Parse the account creation date so we can format a friendly "Member since" label.
    final DateTime joinedDate =
        DateTime.tryParse(user["createdAt"]?.toString() ?? "") ??
        DateTime.now();

    const months = [
      "Jan",
      "Feb",
      "Mar",
      "Apr",
      "May",
      "Jun",
      "Jul",
      "Aug",
      "Sep",
      "Oct",
      "Nov",
      "Dec",
    ];

    // Extract clean strings for name, email, and travel bio from the user map.
    final name = user["name"]?.toString().trim().isNotEmpty == true
        ? user["name"].toString().trim()
        : "Traveler";
    final email = user["email"]?.toString().trim() ?? "";
    final bio = user["bio"]?.toString().trim() ?? "";

    // Main deep-teal gradient card container at the top of the Profile screen.
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF0F2942), Color(0xFF1E4E68), Color(0xFF136F63)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(26),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF0F2942).withValues(alpha: 0.25),
            blurRadius: 20,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: Column(
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Tappable profile avatar with a small green camera icon overlay in the bottom-right corner.
              GestureDetector(
                onTap: onAvatarTap,
                child: Stack(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(3),
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        border: Border.all(
                          color: Colors.white.withValues(alpha: 0.85),
                          width: 2.5,
                        ),
                      ),
                      child: buildUserAvatar(user: user, size: 92),
                    ),
                    Positioned(
                      bottom: 0,
                      right: 0,
                      child: Container(
                        padding: const EdgeInsets.all(7),
                        decoration: BoxDecoration(
                          color: const Color(0xFF10B981),
                          shape: BoxShape.circle,
                          border: Border.all(color: Colors.white, width: 2),
                        ),
                        child: const Icon(
                          Icons.camera_alt_rounded,
                          size: 15,
                          color: Colors.white,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 16),
              // Right-hand column displaying the traveler's name, email, AI persona pill, and join date.
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      name,
                      style: const TextStyle(
                        fontSize: 21,
                        fontWeight: FontWeight.w800,
                        color: Colors.white,
                        letterSpacing: -0.3,
                      ),
                    ),
                    if (email.isNotEmpty)
                      Text(
                        email,
                        style: TextStyle(
                          fontSize: 13,
                          color: Colors.white.withValues(alpha: 0.8),
                        ),
                      ),
                    const SizedBox(height: 10),
                    // Golden pill badge highlighting the user's AI-derived travel personality.
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 11,
                        vertical: 5,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.amber.shade400.withValues(alpha: 0.2),
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(
                          color: Colors.amber.shade300.withValues(alpha: 0.6),
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.auto_awesome_rounded,
                            size: 14,
                            color: Colors.amber.shade300,
                          ),
                          const SizedBox(width: 6),
                          Flexible(
                            child: Text(
                              travelPersonalityLabel,
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: Colors.amber.shade100,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 8),
                    // Verified member row showing the month and year the traveler joined.
                    Row(
                      children: [
                        Icon(
                          Icons.verified_user_outlined,
                          size: 13,
                          color: Colors.tealAccent.shade100,
                        ),
                        const SizedBox(width: 5),
                        Text(
                          "Member since ${months[joinedDate.month - 1]} ${joinedDate.year}",
                          style: TextStyle(
                            fontSize: 11.5,
                            color: Colors.white.withValues(alpha: 0.8),
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
          // Show the user's personal travel motto or bio in italics when available.
          if (bio.isNotEmpty) ...[
            const SizedBox(height: 14),
            Align(
              alignment: Alignment.centerLeft,
              child: Text(
                bio,
                style: TextStyle(
                  fontSize: 13,
                  color: Colors.white.withValues(alpha: 0.9),
                  fontStyle: FontStyle.italic,
                ),
              ),
            ),
          ],
          // Show up to four top travel interest hashtag chips calculated from trips and chats.
          if (topInterests.isNotEmpty) ...[
            const SizedBox(height: 14),
            Align(
              alignment: Alignment.centerLeft,
              child: Wrap(
                spacing: 6,
                runSpacing: 6,
                children: topInterests.take(4).map((interest) {
                  final formatted = interest.isNotEmpty
                      ? interest[0].toUpperCase() + interest.substring(1)
                      : interest;
                  return Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Text(
                      "#$formatted",
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: Colors.white,
                      ),
                    ),
                  );
                }).toList(),
              ),
            ),
          ],
          const SizedBox(height: 18),
          // Full-width white button that opens the Edit Profile bottom sheet.
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: Colors.white,
                foregroundColor: const Color(0xFF0F2942),
                padding: const EdgeInsets.symmetric(vertical: 11),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
              onPressed: onEditProfile,
              icon: const Icon(Icons.edit_outlined, size: 18),
              label: const Text(
                "Edit Profile",
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
