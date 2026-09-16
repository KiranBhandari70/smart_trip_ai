import 'package:flutter/foundation.dart';
import 'package:google_sign_in/google_sign_in.dart';

class GoogleAuthService {
  final GoogleSignIn _googleSignIn = GoogleSignIn.instance;

  bool _initialized = false;

  Future<void> _initialize() async {
    if (_initialized) return;

    await _googleSignIn.initialize(
      serverClientId: '1061728394907-7f4m2m56df4df4odjphcae4qe5o6qp17.apps.googleusercontent.com',
    );

    _initialized = true;
  }

  Future<GoogleSignInAccount?> signIn() async {
    try {
      await _initialize();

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

  Future<void> signOut() async {
    try {
      await _googleSignIn.signOut();
    } catch (e) {
      debugPrint('Sign Out Error: $e');
    }
  }

  Future<void> disconnect() async {
    try {
      await _googleSignIn.disconnect();
    } catch (e) {
      debugPrint('Disconnect Error: $e');
    }
  }
}
