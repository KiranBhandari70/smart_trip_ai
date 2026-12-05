// This widget provides fingerprint and face biometric login on the Login screen.
// It uses the device's local authentication sensor and logs the user into HomeDashboard when verified.

import 'package:flutter/material.dart';
import 'package:local_auth/local_auth.dart';
import 'package:provider/provider.dart';
import 'package:smart_trip_ai/features/home/home_dashboard.dart';
import '../../features/authentication/providers/auth_provider.dart';

// Stateful widget that renders a fingerprint button and triggers biometric verification.
class Biometric extends StatefulWidget {
  const Biometric({super.key});

  @override
  State<Biometric> createState() => _BiometricState();
}

// State class that manages the LocalAuthentication prompt, loading flag, and status feedback text.
class _BiometricState extends State<Biometric> {
  // Instance of Flutter's local_auth plugin to talk to fingerprint or face hardware.
  final LocalAuthentication _auth = LocalAuthentication();

  // Tracks whether a biometric scan is currently active and stores any status or error message.
  bool _isAuthenticating = false;
  String _message = '';

  // Checks hardware support, opens the OS biometric prompt, and restores the user's session.
  Future<void> _authenticate() async {
    // Prevent overlapping biometric prompts if one is already running.
    if (_isAuthenticating) return;

    try {
      setState(() {
        _isAuthenticating = true;
        _message = '';
      });

      // Check if the phone supports biometrics and has fingerprints or face ID enrolled.
      final bool canAuthenticate =
          await _auth.canCheckBiometrics ||
              await _auth.isDeviceSupported();

      if (!canAuthenticate) {
        setState(() {
          _message = 'Biometric authentication is not available.';
        });
        return;
      }

      // Show the native fingerprint or face scan dialog to the user.
      final bool authenticated = await _auth.authenticate(
        localizedReason: 'Authenticate to continue to Smart Trip AI',
        biometricOnly: true,
        persistAcrossBackgrounding: true,
      );

      if (!mounted) return;

      // If the fingerprint scan succeeded, log in using saved secure credentials in AuthProvider.
      if (authenticated) {
        setState(() => _message = 'Verifying...');
        
        final authProvider = Provider.of<AuthProvider>(context, listen: false);
        final response = await authProvider.loginWithBiometrics();

        if (!mounted) return;

        // Navigate straight to HomeDashboard when biometric login succeeds.
        if (response['success'] == true) {
          Navigator.pushReplacement(
            context,
            MaterialPageRoute(
              builder: (context)=> const HomeDashboard(),
            ),
          );
        } else {
          setState(() {
            _message = response['message'] ?? 'Login failed';
          });
        }
      } else {
        setState(() {
          _message = 'Authentication Failed';
        });
      }
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _message = 'Authentication Error';
      });

      debugPrint('Biometric Error: $e');
    } finally {
      // Reset the authenticating flag once the scan and login check finish.
      if (mounted) {
        setState(() {
          _isAuthenticating = false;
        });
      }
    }
  }


  // Automatically launches the biometric scan right after the widget appears on screen.
  @override
  void initState() {
    super.initState();

    WidgetsBinding.instance.addPostFrameCallback((_) {
      _authenticate();
    });
  }

  // Builds the circular fingerprint icon button and displays status messages underneath it.
  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Tappable circular button that lets the user retry fingerprint authentication.
        GestureDetector(
          onTap: _authenticate,
          child: Container(
            padding: const EdgeInsets.all(15),
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              color: Colors.white54,
            ),
            child: const Icon(
              Icons.fingerprint_sharp,
              size: 50,
              color: Colors.black87,
            ),
          ),
        ),
        // Show feedback text such as Verifying or error messages when non-empty.
        if (_message.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text(
            _message,
            textAlign: TextAlign.center,
            style: const TextStyle(
              color: Colors.indigo,
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ],
    );
  }
}
