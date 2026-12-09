// Main Traveler Profile screen for the Smart Trip AI Flutter app.
// Displays the user's header banner, travel statistics, AI personalization insights,
// avatar/photo picker, personal info editor, biometric login toggle, password dialog, and account controls.
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_file_dialog/flutter_file_dialog.dart';
import 'package:local_auth/local_auth.dart';
import 'package:provider/provider.dart';

import '../../../core/utils/validators.dart';
import '../../authentication/presentation/login_screen.dart';
import '../../authentication/presentation/terms_and_conditions.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../chat/models/message_model.dart';
import '../../chat/providers/chat_provider.dart';
import '../../home/home_dashboard.dart';
import '../../itinerary/presentation/generate_trip_screen.dart';
import '../../itinerary/providers/trip_provider.dart';
import '../../settings/smart_trip_AI.dart';
import '../widgets/profile_header.dart';
import '../widgets/profile_menu_item.dart';
import '../widgets/section_title.dart';
import '../widgets/statistics_grid.dart';
import 'my_trips_screen.dart';
import 'profile_feature_screens.dart';

// Stateful screen widget representing the main Traveler Profile tab.
class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

// State class managing profile statistics, AI persona calculation, security sheets, and account dialogs.
class _ProfileScreenState extends State<ProfileScreen> {
  // LocalAuthentication instance used to check fingerprint or face unlock hardware support.
  final LocalAuthentication _localAuth = LocalAuthentication();

  // Refreshes the user's saved trips and chat history sessions after the screen first mounts.
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _refreshData();
    });
  }

  // Fetches both saved itineraries and chat sessions in parallel so profile stats stay up to date.
  Future<void> _refreshData() async {
    final auth = context.read<AuthProvider>();
    final tripProvider = context.read<TripProvider>();
    final chatProvider = context.read<ChatProvider>();
    final token = auth.token;
    if (token != null) {
      await Future.wait([
        tripProvider.fetchUserTrips(token),
        chatProvider.fetchAllSessions(token),
      ]);
    }
  }

  // Calculates weighted frequency scores for travel interest categories across preferences, trips, and chats.
  Map<String, int> _computeInterestCounts(
    Map<String, dynamic> user,
    List<dynamic> trips,
    ChatProvider chatProvider,
  ) {
    final counts = <String, int>{};

    // Normalizes raw interest keywords into clean Nepal travel categories and adds to their score.
    void increment(String raw, [int weight = 1]) {
      final clean = raw.trim().toLowerCase();
      if (clean.isEmpty) return;
      String normalized = clean[0].toUpperCase() + clean.substring(1);
      if (clean.contains('trek') ||
          clean.contains('hike') ||
          clean.contains('hiking') ||
          clean.contains('adv') ||
          clean.contains('raft') ||
          clean.contains('paraglid')) {
        normalized = 'Adventure & Trekking';
      } else if (clean.contains('natur') ||
          clean.contains('lake') ||
          clean.contains('mountain') ||
          clean.contains('scenic') ||
          clean.contains('view')) {
        normalized = 'Nature & Mountains';
      } else if (clean.contains('cultur') ||
          clean.contains('heritag') ||
          clean.contains('temple') ||
          clean.contains('stupa') ||
          clean.contains('relig') ||
          clean.contains('history')) {
        normalized = 'Culture & Heritage';
      } else if (clean.contains('food') ||
          clean.contains('culinar') ||
          clean.contains('cafe') ||
          clean.contains('thakali') ||
          clean.contains('newari')) {
        normalized = 'Local Food & Dining';
      } else if (clean.contains('wild') ||
          clean.contains('safari') ||
          clean.contains('jungle') ||
          clean.contains('park')) {
        normalized = 'Wildlife & Safari';
      } else if (clean.contains('relax') ||
          clean.contains('peace') ||
          clean.contains('yoga') ||
          clean.contains('wellness')) {
        normalized = 'Wellness & Relaxation';
      }
      counts[normalized] = (counts[normalized] ?? 0) + weight;
    }

    // Count interests explicitly saved in the user's account travel preferences with high weight.
    final prefs = user['travelPreferences'] is Map
        ? Map<String, dynamic>.from(user['travelPreferences'] as Map)
        : <String, dynamic>{};
    if (prefs['interests'] is List) {
      for (final item in prefs['interests'] as List) {
        increment(item.toString(), 3);
      }
    }

    // Scan all saved trips, their preferences, and daily matched activity tags for interest signals.
    for (final rawTrip in trips) {
      if (rawTrip is! Map) continue;
      final trip = Map<String, dynamic>.from(rawTrip);
      increment((trip['travelType'] ?? '').toString(), 2);

      final tripPrefs = trip['preferences'] is Map
          ? Map<String, dynamic>.from(trip['preferences'] as Map)
          : <String, dynamic>{};
      if (tripPrefs['interests'] is List) {
        for (final item in tripPrefs['interests'] as List) {
          increment(item.toString(), 2);
        }
      }

      final days = trip['days'] is List ? trip['days'] as List : const [];
      for (final d in days) {
        if (d is! Map) continue;
        final activities =
            d['activities'] is List ? d['activities'] as List : const [];
        for (final a in activities) {
          if (a is! Map) continue;
          if (a['matchedInterests'] is List) {
            for (final m in a['matchedInterests'] as List) {
              increment(m.toString(), 1);
            }
          }
        }
      }
    }

    // Check recent user chat messages for travel interest keywords like trekking, heritage, or safari.
    for (final msg in chatProvider.messages) {
      if (msg.sender != MessageSender.user) continue;
      final text = msg.text.toLowerCase();
      for (final kw in [
        'adventure',
        'trek',
        'hiking',
        'nature',
        'mountain',
        'lake',
        'culture',
        'temple',
        'heritage',
        'food',
        'wildlife',
        'safari',
        'relax',
      ]) {
        if (text.contains(kw)) {
          increment(kw, 2);
        }
      }
    }

    // Also scan saved chat session titles so past conversations contribute to the AI persona.
    for (final s in chatProvider.chatSessions) {
      if (s is! Map) continue;
      final title = (s['title'] ?? '').toString().toLowerCase();
      for (final kw in [
        'adventure',
        'trek',
        'nature',
        'culture',
        'food',
        'safari',
      ]) {
        if (title.contains(kw)) {
          increment(kw, 1);
        }
      }
    }

    // Provide sensible starter Nepal interest scores for brand-new accounts with no history yet.
    if (counts.isEmpty) {
      counts['Nature & Mountains'] = 3;
      counts['Culture & Heritage'] = 2;
      counts['Adventure & Trekking'] = 2;
    }

    // Sort interest categories from highest frequency to lowest before returning.
    final sortedEntries = counts.entries.toList()
      ..sort((a, b) => b.value.compareTo(a.value));
    return Map<String, int>.fromEntries(sortedEntries);
  }

  // Maps the user's top-scoring interest category to a friendly AI Travel Personality badge title.
  String _derivePersonalityLabel(Map<String, int> interestCounts) {
    if (interestCounts.isEmpty) return 'Himalayan Explorer';
    final top = interestCounts.keys.first.toLowerCase();
    if (top.contains('adventure') || top.contains('trek')) {
      return 'Himalayan Adventure Explorer';
    }
    if (top.contains('nature') || top.contains('mountain')) {
      return 'Nature & Scenic Lover';
    }
    if (top.contains('culture') || top.contains('heritage')) {
      return 'Cultural & Heritage Seeker';
    }
    if (top.contains('food')) {
      return 'Culinary & Local Explorer';
    }
    if (top.contains('wildlife') || top.contains('safari')) {
      return 'Wildlife & Safari Enthusiast';
    }
    if (top.contains('wellness') || top.contains('relax')) {
      return 'Serene Escape Seeker';
    }
    return 'Personalized Nepal Explorer';
  }

  // Counts how many unique Nepal destinations appear across the user's saved trips and saved places.
  int _computeUniqueDestinationsCount(
    List<dynamic> trips,
    Map<String, dynamic> user,
  ) {
    final destinations = <String>{};
    for (final raw in trips) {
      if (raw is! Map) continue;
      final dest = (raw['destination'] ?? '').toString().trim();
      if (dest.isNotEmpty) {
        destinations.add(dest.toLowerCase());
      }
    }
    if (user['savedPlaces'] is List) {
      for (final item in user['savedPlaces'] as List) {
        if (item is Map) {
          final city = (item['city'] ?? '').toString().trim();
          if (city.isNotEmpty) destinations.add(city.toLowerCase());
        }
      }
    }
    return destinations.length;
  }

  // Lets the user pick an image file under 4 MB from their phone, encodes it as base64, and saves it.
  Future<void> _pickImageFromDevice() async {
    final auth = context.read<AuthProvider>();
    final messenger = ScaffoldMessenger.of(context);
    try {
      final filePath = await FlutterFileDialog.pickFile(
        params: const OpenFileDialogParams(
          dialogType: OpenFileDialogType.image,
        ),
      );
      if (filePath == null || !mounted) return;
      final file = File(filePath);
      final bytes = await file.readAsBytes();
      // Reject images larger than 4 MB so profile payloads stay fast and lightweight.
      if (bytes.length > 4 * 1024 * 1024) {
        if (!mounted) return;
        messenger.showSnackBar(
          const SnackBar(
            content: Text('Please choose an image smaller than 4 MB.'),
          ),
        );
        return;
      }
      // Convert image bytes into a base64 data URI and persist to the backend user profile.
      final base64Str = 'data:image/jpeg;base64,${base64Encode(bytes)}';
      if (!mounted) return;
      final res = await auth.updateProfile({
        'profilePicture': base64Str,
      });
      if (!mounted) return;
      messenger.showSnackBar(
        SnackBar(
          content: Text(
            res['success'] == true
                ? 'Profile picture updated and saved to database!'
                : 'Profile picture saved locally.',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      messenger.showSnackBar(
        SnackBar(content: Text('Could not pick image: $e')),
      );
    }
  }

  // Opens a bottom sheet where users can either upload a device photo or pick a Nepal preset avatar.
  void _showAvatarPickerSheet(Map<String, dynamic> user) {
    final currentAvatar = (user['profilePicture'] ?? '').toString();
    final auth = context.read<AuthProvider>();
    final messenger = ScaffoldMessenger.of(context);

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(20, 20, 20, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Expanded(
                      child: Text(
                        'Update Profile Picture',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                    IconButton(
                      onPressed: () => Navigator.pop(ctx),
                      icon: const Icon(Icons.close),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  'Upload a photo from your device or choose a Nepal Explorer avatar.',
                  style: TextStyle(fontSize: 12.5, color: Colors.grey.shade600),
                ),
                const SizedBox(height: 16),
                // Button to launch the native device gallery picker.
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: () {
                      Navigator.pop(ctx);
                      _pickImageFromDevice();
                    },
                    icon: const Icon(Icons.photo_library_outlined),
                    label: const Text('Upload Photo from Device'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF0F3D3E),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 13),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                const Text(
                  'Or Select a Nepal Explorer Avatar',
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13.5),
                ),
                const SizedBox(height: 14),
                // Grid of themed Nepal Explorer preset avatars (Everest, Phewa, Stupa, Rhino, Tea Hills).
                Center(
                  child: Wrap(
                    spacing: 18,
                    runSpacing: 16,
                    alignment: WrapAlignment.center,
                    children: ProfileHeader.presetAvatars.entries.map((entry) {
                      final key = entry.key;
                      final data = entry.value;
                      final colors = data['colors'] as List<Color>;
                      final isSelected = currentAvatar == key;
                      return GestureDetector(
                        onTap: () async {
                          Navigator.pop(ctx);
                          await auth.updateProfile({
                            'profilePicture': key,
                          });
                          if (!mounted) return;
                          messenger.showSnackBar(
                            SnackBar(
                              content: Text('${data['label']} avatar saved!'),
                            ),
                          );
                        },
                        child: SizedBox(
                          width: 84,
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                width: 58,
                                height: 58,
                                decoration: BoxDecoration(
                                  shape: BoxShape.circle,
                                  gradient: LinearGradient(colors: colors),
                                  border: Border.all(
                                    color: isSelected
                                        ? const Color(0xFF0F3D3E)
                                        : Colors.transparent,
                                    width: 3,
                                  ),
                                  boxShadow: [
                                    BoxShadow(
                                      color: colors.first.withValues(alpha: 0.25),
                                      blurRadius: 8,
                                      offset: const Offset(0, 4),
                                    ),
                                  ],
                                ),
                                child: Icon(
                                  data['icon'] as IconData,
                                  color: Colors.white,
                                  size: 28,
                                ),
                              ),
                              const SizedBox(height: 6),
                              Text(
                                data['label'] as String,
                                textAlign: TextAlign.center,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(
                                  fontSize: 11.5,
                                  fontWeight: isSelected
                                      ? FontWeight.w800
                                      : FontWeight.w600,
                                  color: isSelected
                                      ? const Color(0xFF0F3D3E)
                                      : Colors.black87,
                                ),
                              ),
                            ],
                          ),
                        ),
                      );
                    }).toList(),
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  // Opens a modal bottom sheet form allowing the user to edit their full name, phone number, and bio.
  void _showEditProfileSheet(Map<String, dynamic> user) {
    final nameCtrl = TextEditingController(
      text: (user['name'] ?? '').toString(),
    );
    final phoneCtrl = TextEditingController(
      text: (user['phone'] ?? '').toString(),
    );
    final bioCtrl = TextEditingController(
      text: (user['bio'] ?? '').toString(),
    );
    final auth = context.read<AuthProvider>();
    final messenger = ScaffoldMessenger.of(context);

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        bool saving = false;
        return StatefulBuilder(
          builder: (ctx, setSheetState) {
            return Padding(
              padding: EdgeInsets.only(
                left: 20,
                right: 20,
                top: 20,
                bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
              ),
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Expanded(
                          child: Text(
                            'Personal Information',
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                        IconButton(
                          onPressed: () => Navigator.pop(ctx),
                          icon: const Icon(Icons.close),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: nameCtrl,
                      decoration: InputDecoration(
                        labelText: 'Full Name',
                        prefixIcon: const Icon(Icons.person_outline),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    // Read-only verified email field so users can see which email is linked.
                    TextField(
                      enabled: false,
                      controller: TextEditingController(
                        text: (user['email'] ?? '').toString(),
                      ),
                      decoration: InputDecoration(
                        labelText: 'Email Address (Verified)',
                        prefixIcon: const Icon(Icons.email_outlined),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: phoneCtrl,
                      keyboardType: TextInputType.phone,
                      decoration: InputDecoration(
                        labelText: 'Phone Number',
                        hintText: '+977 98XXXXXXXX',
                        prefixIcon: const Icon(Icons.phone_outlined),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: bioCtrl,
                      maxLines: 3,
                      decoration: InputDecoration(
                        labelText: 'Travel Bio & Motto',
                        hintText:
                            'e.g., Exploring the Himalayas one trail at a time...',
                        prefixIcon: const Icon(Icons.edit_note_outlined),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                    const SizedBox(height: 14),
                    OutlinedButton.icon(
                      onPressed: () {
                        Navigator.pop(ctx);
                        _showAvatarPickerSheet(user);
                      },
                      icon: const Icon(Icons.camera_alt_outlined, size: 18),
                      label: const Text('Change Profile Picture'),
                    ),
                    const SizedBox(height: 18),
                    // Submit button that sends updated personal fields to AuthProvider.updateProfile.
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton(
                        onPressed: saving
                            ? null
                            : () async {
                                final sheetNavigator = Navigator.of(ctx);
                                setSheetState(() => saving = true);
                                final res = await auth.updateProfile({
                                  'name': nameCtrl.text.trim(),
                                  'phone': phoneCtrl.text.trim(),
                                  'bio': bioCtrl.text.trim(),
                                });
                                if (!mounted) return;
                                sheetNavigator.pop();
                                messenger.showSnackBar(
                                  SnackBar(
                                    content: Text(
                                      res['success'] == true
                                          ? 'Personal information saved!'
                                          : 'Personal information updated.',
                                    ),
                                  ),
                                );
                              },
                        style: ElevatedButton.styleFrom(
                          backgroundColor: const Color(0xFF0F3D3E),
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(vertical: 14),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(14),
                          ),
                        ),
                        child: Text(
                          saving ? 'Saving...' : 'Save Changes',
                          style: const TextStyle(fontWeight: FontWeight.w700),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            );
          },
        );
      },
    );
  }

  // Shows a dialog where the user enters their current password and sets a new verified password.
  void _showChangePasswordDialog() {
    final currentCtrl = TextEditingController();
    final newCtrl = TextEditingController();
    final confirmCtrl = TextEditingController();
    final auth = context.read<AuthProvider>();
    final messenger = ScaffoldMessenger.of(context);

    showDialog(
      context: context,
      builder: (ctx) {
        bool loading = false;
        return StatefulBuilder(
          builder: (ctx, setDialogState) {
            return AlertDialog(
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(20),
              ),
              title: const Text(
                'Change Password',
                style: TextStyle(fontWeight: FontWeight.w800),
              ),
              content: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    TextField(
                      controller: currentCtrl,
                      obscureText: true,
                      decoration: const InputDecoration(
                        labelText: 'Current Password',
                        prefixIcon: Icon(Icons.lock_outline),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: newCtrl,
                      obscureText: true,
                      decoration: const InputDecoration(
                        labelText: 'New Password (min 8 chars, A-Z, 0-9, symbol)',
                        prefixIcon: Icon(Icons.vpn_key_outlined),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: confirmCtrl,
                      obscureText: true,
                      decoration: const InputDecoration(
                        labelText: 'Confirm New Password',
                        prefixIcon: Icon(Icons.verified_user_outlined),
                      ),
                    ),
                  ],
                ),
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(ctx),
                  child: const Text('Cancel'),
                ),
                // Validates strong password rules and confirmation match before calling AuthProvider.changePassword.
                ElevatedButton(
                  onPressed: loading
                      ? null
                      : () async {
                          if (currentCtrl.text.isEmpty) {
                            messenger.showSnackBar(
                              const SnackBar(
                                content: Text(
                                  'Please enter your current password.',
                                ),
                              ),
                            );
                            return;
                          }
                          final passwordError = Validators.validatePassword(
                            newCtrl.text,
                          );
                          if (passwordError != null) {
                            messenger.showSnackBar(
                              SnackBar(content: Text(passwordError)),
                            );
                            return;
                          }
                          if (newCtrl.text != confirmCtrl.text) {
                            messenger.showSnackBar(
                              const SnackBar(
                                content: Text('New passwords do not match.'),
                              ),
                            );
                            return;
                          }
                          final dialogNavigator = Navigator.of(ctx);
                          setDialogState(() => loading = true);
                          final res = await auth.changePassword(
                            currentPassword: currentCtrl.text,
                            newPassword: newCtrl.text,
                          );
                          if (!mounted) return;
                          dialogNavigator.pop();
                          messenger.showSnackBar(
                            SnackBar(
                              content: Text(
                                res['success'] == true
                                    ? 'Password changed successfully!'
                                    : (res['message']?.toString() ??
                                          'Failed to change password.'),
                              ),
                            ),
                          );
                        },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF0F3D3E),
                    foregroundColor: Colors.white,
                  ),
                  child: Text(loading ? 'Updating...' : 'Update Password'),
                ),
              ],
            );
          },
        );
      },
    );
  }

  // Opens the Privacy & Security sheet with a biometric login switch and a Terms & Privacy link.
  void _showPrivacySecuritySheet(AuthProvider authProvider) {
    final messenger = ScaffoldMessenger.of(context);
    showModalBottomSheet(
      context: context,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setSheetState) {
            return Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Privacy & Security',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
                  ),
                  const SizedBox(height: 12),
                  // Toggle switch that verifies fingerprint/face support before enabling biometric sign-in.
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text(
                      'Biometric Login',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: const Text(
                      'Use fingerprint or face authentication for quick sign-in',
                    ),
                    value: authProvider.biometricEnabled,
                    onChanged: (val) async {
                      if (val) {
                        try {
                          final supported =
                              await _localAuth.canCheckBiometrics ||
                              await _localAuth.isDeviceSupported();
                          if (!supported) {
                            if (mounted) {
                              messenger.showSnackBar(
                                const SnackBar(
                                  content: Text(
                                    'Biometrics not supported on this device',
                                  ),
                                ),
                              );
                            }
                            return;
                          }
                          final authenticated = await _localAuth.authenticate(
                            localizedReason:
                                'Confirm biometric login for Smart Trip AI',
                          );
                          if (authenticated) {
                            await authProvider.toggleBiometric(true);
                            setSheetState(() {});
                            if (mounted) {
                              messenger.showSnackBar(
                                const SnackBar(
                                  content: Text(
                                    'Biometric login enabled for your account!',
                                  ),
                                ),
                              );
                            }
                          }
                        } catch (e) {
                          if (mounted) {
                            messenger.showSnackBar(
                              SnackBar(content: Text('Biometric error: $e')),
                            );
                          }
                        }
                      } else {
                        await authProvider.toggleBiometric(false);
                        setSheetState(() {});
                      }
                    },
                  ),
                  const Divider(),
                  // Link tile navigating to the Terms & Privacy Policy screen.
                  ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: const Icon(
                      Icons.description_outlined,
                      color: Color(0xFF0F3D3E),
                    ),
                    title: const Text(
                      'Terms & Privacy Policy',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: const Text(
                      'Read how Smart Trip AI protects your travel & chat data',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () {
                      Navigator.pop(ctx);
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => const TermsAndConditions(),
                        ),
                      );
                    },
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  // Opens the Help & Travel Support bottom sheet containing expandable FAQs and Nepal helpline details.
  void _showHelpSupportSheet() {
    showModalBottomSheet(
      context: context,
      backgroundColor: Colors.white,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Help & Travel Support',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 12),
              _buildFaqTile(
                'How does Budget-Aware AI planning work?',
                'Smart Trip AI uses a Genetic Algorithm + LLM enrichment to allocate your NPR budget across hotels, transportation, and daily attractions while suggesting slight budget upgrades.',
              ),
              _buildFaqTile(
                'How do I edit & export my itinerary as PDF?',
                'Open any itinerary card, tap the Edit icon to customize activities or costs, tap Save, and tap PDF to export a numbered Trip_Itinerary_N.pdf.',
              ),
              _buildFaqTile(
                'What happens if I deactivate/delete my account?',
                'Your account is deactivated for 15 days. Logging back in within 15 days restores everything automatically; otherwise it is permanently deleted after 15 days.',
              ),
              const SizedBox(height: 10),
              // Support contact box showing support email and the Nepal Tourist Police emergency number.
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: const Color(0xFFF3F6F9),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.support_agent, color: Color(0xFF0F3D3E)),
                    SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        'Need assistance in Nepal? Email support@smarttripai.com.np or Nepal Tourist Police Hotline: 1144.',
                        style: TextStyle(fontSize: 12.5, height: 1.4),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),
            ],
          ),
        );
      },
    );
  }

  // Helper widget that renders a single collapsible FAQ question-and-answer item.
  Widget _buildFaqTile(String q, String a) {
    return ExpansionTile(
      tilePadding: EdgeInsets.zero,
      title: Text(
        q,
        style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700),
      ),
      children: [
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Text(
            a,
            style: TextStyle(
              fontSize: 12.5,
              color: Colors.grey.shade700,
              height: 1.4,
            ),
          ),
        ),
      ],
    );
  }

  // Displays a confirmation dialog before logging the user out and returning to LoginScreen.
  Future<void> _confirmLogout(AuthProvider authProvider) async {
    final navigator = Navigator.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        title: const Text(
          'Log Out',
          style: TextStyle(fontWeight: FontWeight.w800),
        ),
        content: const Text(
          'Are you sure you want to log out of Smart Trip AI?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFF0F3D3E),
              foregroundColor: Colors.white,
            ),
            child: const Text('Log Out'),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted) {
      final chatProvider = context.read<ChatProvider>();
      final tripProvider = context.read<TripProvider>();
      chatProvider.clearState();
      tripProvider.clearState();
      await authProvider.logout();
      if (!mounted) return;
      navigator.pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const LoginScreen()),
        (route) => false,
      );
    }
  }

  // Shows a warning dialog explaining the 15-day account deactivation and permanent deletion rule.
  Future<void> _confirmDeactivateDeleteAccount(
    AuthProvider authProvider,
  ) async {
    final navigator = Navigator.of(context);
    final messenger = ScaffoldMessenger.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        title: const Row(
          children: [
            Icon(Icons.warning_amber_rounded, color: Color(0xFFD92D20)),
            SizedBox(width: 8),
            Expanded(
              child: Text(
                'Deactivate & Delete Account',
                style: TextStyle(fontWeight: FontWeight.w800, fontSize: 17),
              ),
            ),
          ],
        ),
        content: const Text(
          'Your account will be deactivated immediately for 15 days.\n\n'
          '• If you log in again within 15 days, your account and all trips will be automatically reactivated.\n'
          '• If you do not log in within 15 days, your account and all saved itineraries will be permanently deleted.',
          style: TextStyle(fontSize: 13.5, height: 1.45),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Keep Account'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFFD92D20),
              foregroundColor: Colors.white,
            ),
            child: const Text('Deactivate (15-Day Delete)'),
          ),
        ],
      ),
    );

    // If confirmed, deactivate the account on the backend and redirect the user to LoginScreen.
    if (confirmed == true && mounted) {
      final chatProvider = context.read<ChatProvider>();
      final tripProvider = context.read<TripProvider>();
      final result = await authProvider.deactivateAccount();
      if (!mounted) return;
      if (result['success'] == true) {
        chatProvider.clearState();
        tripProvider.clearState();
        messenger.showSnackBar(
          SnackBar(
            duration: const Duration(seconds: 5),
            content: Text(
              result['message']?.toString() ??
                  'Account deactivated for 15 days. Log in within 15 days to restore.',
            ),
          ),
        );
        navigator.pushAndRemoveUntil(
          MaterialPageRoute(builder: (_) => const LoginScreen()),
          (route) => false,
        );
      } else {
        messenger.showSnackBar(
          SnackBar(
            content: Text(
              result['message']?.toString() ?? 'Failed to deactivate account.',
            ),
          ),
        );
      }
    }
  }

  // Builds the full Traveler Profile page, computing live stats and laying out all menu sections.
  @override
  Widget build(BuildContext context) {
    final authProvider = context.watch<AuthProvider>();
    final tripProvider = context.watch<TripProvider>();
    final chatProvider = context.watch<ChatProvider>();

    // Fall back to default placeholder user info if authProvider.user has not loaded yet.
    final user = authProvider.user ??
        <String, dynamic>{
          'name': 'Nepal Traveler',
          'email': 'traveler@smarttripai.com',
        };

    // Derive AI travel interests and personality label from user preferences, trips, and chats.
    final trips = tripProvider.userTrips;
    final interestCounts = _computeInterestCounts(user, trips, chatProvider);
    final personalityLabel = _derivePersonalityLabel(interestCounts);
    final topInterests = interestCounts.keys.take(4).toList();

    // Calculate summary counts for the three-card Travel Statistics grid.
    final totalTripsPlanned =
        chatProvider.chatSessions.length > trips.length
            ? chatProvider.chatSessions.length
            : trips.length;
    final destinationsExplored = _computeUniqueDestinationsCount(trips, user);
    final savedTripsCount = trips.length;

    final wishlistCount =
        user['wishlist'] is List ? (user['wishlist'] as List).length : 0;

    return Scaffold(
      backgroundColor: const Color(0xFFF4F7F6),
      appBar: AppBar(
        backgroundColor: const Color(0xFFF4F7F6),
        elevation: 0,
        scrolledUnderElevation: 0,
        title: const Text(
          'Traveler Profile',
          style: TextStyle(
            fontWeight: FontWeight.w800,
            color: Color(0xFF1B2430),
            fontSize: 20,
          ),
        ),
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: _refreshData,
          color: const Color(0xFF0F3D3E),
          child: SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Top gradient profile card with avatar picker, AI persona pill, and Edit Profile button.
                ProfileHeader(
                  user: user,
                  travelPersonalityLabel: personalityLabel,
                  topInterests: topInterests,
                  onAvatarTap: () => _showAvatarPickerSheet(user),
                  onEditProfile: () => _showEditProfileSheet(user),
                ),
                const SizedBox(height: 24),

                // Travel Statistics section displaying Total Trips, Destinations Explored, and Saved Trips.
                const SectionTitle(
                  title: 'Travel Statistics',
                  subtitle: 'Your Nepal journey footprint & planned adventures',
                ),
                const SizedBox(height: 12),
                StatisticsGrid(
                  tripsPlannedCount: totalTripsPlanned,
                  destinationsExploredCount: destinationsExplored,
                  savedTripsCount: savedTripsCount,
                ),
                const SizedBox(height: 26),

                // Travel Management menu tiles for My Trips and My Wishlist.
                const SectionTitle(
                  title: 'Travel Management',
                  subtitle: 'Organize itineraries & bucket-list destinations',
                ),
                const SizedBox(height: 12),
                ProfileMenuTile(
                  icon: Icons.card_travel_rounded,
                  title: 'My Trips',
                  subtitle: 'Upcoming, completed, draft & archived itineraries',
                  badgeText: '$savedTripsCount',
                  iconColor: const Color(0xFF0F3D3E),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const MyTripsScreen()),
                  ),
                ),
                ProfileMenuTile(
                  icon: Icons.favorite_border_rounded,
                  title: 'My Wishlist',
                  subtitle: 'Nepal destinations you dream of visiting next',
                  badgeText: wishlistCount > 0 ? '$wishlistCount' : null,
                  iconColor: const Color(0xFFD97706),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const WishlistScreen()),
                  ),
                ),
                const SizedBox(height: 22),

                // AI Personalization menu tiles for AI Recommendations, Personality, and Budget & Expenses.
                const SectionTitle(
                  title: 'AI Personalization',
                  subtitle: 'Your travel persona, recommendations & budgets',
                ),
                const SizedBox(height: 12),
                ProfileMenuTile(
                  icon: Icons.auto_awesome_outlined,
                  title: 'AI Recommendations',
                  subtitle:
                      'Personalized Nepal destinations & activities for you',
                  badgeText: 'AI',
                  iconColor: const Color(0xFF7C3AED),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => AiPersonalizationDetailScreen(
                        mode: 'recommendations',
                        personalityLabel: personalityLabel,
                        interestCounts: interestCounts,
                      ),
                    ),
                  ),
                ),
                ProfileMenuTile(
                  icon: Icons.psychology_outlined,
                  title: 'AI Travel Personality',
                  subtitle: personalityLabel,
                  iconColor: const Color(0xFF2E8B57),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => AiPersonalizationDetailScreen(
                        mode: 'personality',
                        personalityLabel: personalityLabel,
                        interestCounts: interestCounts,
                      ),
                    ),
                  ),
                ),
                ProfileMenuTile(
                  icon: Icons.account_balance_wallet_outlined,
                  title: 'Budget & Expenses',
                  subtitle:
                      'Estimated budget vs. AI-allocated travel expenditure',
                  iconColor: const Color(0xFF0284C7),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => const BudgetExpensesScreen(),
                    ),
                  ),
                ),
                const SizedBox(height: 22),

                // Account & Settings menu cards for personal info, security, password, support, about, logout, and delete.
                const SectionTitle(
                  title: 'Account & Settings',
                  subtitle: 'Security, profile details & account controls',
                ),
                const SizedBox(height: 12),
                ProfileMenuTile(
                  icon: Icons.person_outline_rounded,
                  title: 'Personal Information',
                  subtitle: 'Name, email, phone number, bio & profile picture',
                  onTap: () => _showEditProfileSheet(user),
                ),
                ProfileMenuTile(
                  icon: Icons.shield_outlined,
                  title: 'Privacy and Security',
                  subtitle: 'Biometric login & data protection settings',
                  onTap: () => _showPrivacySecuritySheet(authProvider),
                ),
                ProfileMenuTile(
                  icon: Icons.lock_reset_rounded,
                  title: 'Change Password',
                  subtitle: 'Update your account password securely',
                  onTap: _showChangePasswordDialog,
                ),
                ProfileMenuTile(
                  icon: Icons.help_outline_rounded,
                  title: 'Help and Support',
                  subtitle: 'FAQs, itinerary tips & Nepal tourist helpline',
                  onTap: _showHelpSupportSheet,
                ),
                ProfileMenuTile(
                  icon: Icons.info_outline_rounded,
                  title: 'About Smart Trip AI',
                  subtitle: 'Vision, mission & AI travel planning engine',
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const AppInfo()),
                  ),
                ),
                ProfileMenuTile(
                  icon: Icons.logout_rounded,
                  title: 'Logout',
                  subtitle: 'Sign out of your account on this device',
                  iconColor: const Color(0xFFB45309),
                  textColor: const Color(0xFFB45309),
                  onTap: () => _confirmLogout(authProvider),
                ),
                ProfileMenuTile(
                  icon: Icons.delete_forever_outlined,
                  title: 'Delete Account',
                  subtitle:
                      'Deactivates for 15 days; auto-deletes if no login in 15 days',
                  iconColor: const Color(0xFFD92D20),
                  textColor: const Color(0xFFD92D20),
                  onTap: () => _confirmDeactivateDeleteAccount(authProvider),
                ),
              ],
            ),
          ),
        ),
      ),
      // Bottom navigation bar highlighting the Profile tab and allowing quick switching to AI Chat, Plan Trip, or My Trips.
      bottomNavigationBar: NavigationBar(
        selectedIndex: 3,
        backgroundColor: Colors.white,
        indicatorColor: const Color(0xFF0F3D3E).withValues(alpha: 0.14),
        onDestinationSelected: (index) {
          if (index == 3) return;
          if (index == 0) {
            Navigator.pushReplacement(
              context,
              MaterialPageRoute(builder: (_) => const HomeDashboard()),
            );
          } else if (index == 1) {
            Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const GenerateTripScreen()),
            );
          } else if (index == 2) {
            Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const MyTripsScreen()),
            );
          }
        },
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.chat_bubble_outline_rounded),
            selectedIcon: Icon(
              Icons.chat_bubble_rounded,
              color: Color(0xFF0F3D3E),
            ),
            label: 'AI Chat',
          ),
          NavigationDestination(
            icon: Icon(Icons.explore_outlined),
            selectedIcon: Icon(Icons.explore, color: Color(0xFF0F3D3E)),
            label: 'Plan Trip',
          ),
          NavigationDestination(
            icon: Icon(Icons.luggage_outlined),
            selectedIcon: Icon(Icons.luggage, color: Color(0xFF0F3D3E)),
            label: 'My Trips',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline_rounded),
            selectedIcon: Icon(Icons.person_rounded, color: Color(0xFF0F3D3E)),
            label: 'Profile',
          ),
        ],
      ),
    );
  }
}
