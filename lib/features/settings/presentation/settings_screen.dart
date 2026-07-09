import 'package:flutter/material.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  bool _biometricEnabled = true;
  bool _notificationsEnabled = true;

  @override
  Widget build(BuildContext context) {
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
            value: _biometricEnabled,
            onChanged: (val) {
              setState(() {
                _biometricEnabled = val;
              });
            },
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
          const ListTile(
            title: Text("Terms of Service"),
            trailing: Icon(Icons.arrow_forward_ios, size: 16),
          ),
        ],
      ),
    );
  }
}
