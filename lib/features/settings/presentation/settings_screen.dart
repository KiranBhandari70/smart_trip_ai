import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:local_auth/local_auth.dart';
import 'package:smart_trip_ai/features/settings/presentation/smart_trip_AI.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../../features/authentication/presentation/terms_and_conditions.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  bool _notificationsEnabled = true;
  final LocalAuthentication _localAuth = LocalAuthentication();

  Future<void> _handleBiometricToggle(bool val, AuthProvider authProvider) async {
    if (val) {
      // If enabling, verify with biometrics first
      try {
        bool canCheck = await _localAuth.canCheckBiometrics || await _localAuth.isDeviceSupported();
        if (!canCheck) {
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text("Biometrics not available on this device")),
            );
          }
          return;
        }

        bool authenticated = await _localAuth.authenticate(
          localizedReason: 'Confirm to enable biometric login',
          persistAcrossBackgrounding: true,
        );

        if (authenticated) {
          await authProvider.toggleBiometric(true);
        }
      } catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text("Error: $e")),
          );
        }
      }
    } else {
      // Just toggle off
      await authProvider.toggleBiometric(false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final authProvider = Provider.of<AuthProvider>(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text("Settings"),
        centerTitle: true,
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text(
            "Account Preferences",
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: Colors.indigo,
            ),
          ),
          const SizedBox(height: 10),
          SwitchListTile(
            title: const Text("Biometric Login"),
            subtitle: const Text("Use fingerprint/face scan to log in"),
            value: authProvider.biometricEnabled,
            onChanged: (val) => _handleBiometricToggle(val, authProvider),
          ),
          SwitchListTile(
            title: const Text("Push Notifications"),
            subtitle: const Text("Receive alerts about your trips"),
            value: _notificationsEnabled,
            onChanged: (val) {
              setState(() {
                _notificationsEnabled = val;
              });
            },
          ),
          const Divider(height: 30),

          const Text(
            "About App",
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: Colors.indigo,
            ),
          ),
          const SizedBox(height: 10),

          const ListTile(
            title: Text("Version"),
            trailing: Text("1.0.0"),
          ),

          ListTile(
            title: const Text("Terms of Service"),
            onTap: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (context) => const TermsAndConditions()),
              );
            },
            trailing: const Icon(Icons.arrow_forward_ios, size: 16),
          ),

          ListTile(
            title: const Text("What we Serve ❤️‍🩹"),
            onTap: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (context) => const AppInfo()),
              );
            },
            trailing: const Icon(Icons.arrow_forward_ios, size: 16),
          ),
        ],
      ),
    );
  }
}
