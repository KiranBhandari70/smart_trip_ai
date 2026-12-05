// This service wraps Google Sign-In so users can log into Smart Trip AI with their Google account.
// It handles initializing the Google SDK, opening the account picker, signing out, and disconnecting.

import 'package:flutter/foundation.dart';
import 'package:google_sign_in/google_sign_in.dart';

// Helper class that manages Google OAuth authentication flows in the mobile app.
class GoogleAuthService {
  // Singleton instance provided by the google_sign_in package.
  final GoogleSignIn _googleSignIn = GoogleSignIn.instance;

  // Tracks whether the Google Sign-In client has already been configured with our client ID.
  bool _initialized = false;

  // Configures GoogleSignIn once using our Google Cloud OAuth server client ID.
  Future<void> _initialize() async {
    if (_initialized) return;

    await _googleSignIn.initialize(
      serverClientId: '1061728394907-7f4m2m56df4df4odjphcae4qe5o6qp17.apps.googleusercontent.com',
    );

    _initialized = true;
  }

  // Opens the Google account selection sheet and returns the chosen GoogleSignInAccount, or null if cancelled.
  Future<GoogleSignInAccount?> signIn() async {
    try {
      await _initialize();

      // Prompt the user to pick a Google account and authenticate.
      final GoogleSignInAccount account =
      await _googleSignIn.authenticate();

      return account;
    } on GoogleSignInException catch (e) {
      debugPrint('Google Sign-In Error: ${e.code}');
      return null;
    } catch (e) {
      debugPrint('Unexpected Error: $e');
      return null;
    }
  }

  // Signs out the current Google user session on this device.
  Future<void> signOut() async {
    try {
      await _googleSignIn.signOut();
    } catch (e) {
      debugPrint('Sign Out Error: $e');
    }
  }

  // Completely revokes Google account access permissions granted to the app.
  Future<void> disconnect() async {
    try {
      await _googleSignIn.disconnect();
    } catch (e) {
      debugPrint('Disconnect Error: $e');
    }
  }
}
