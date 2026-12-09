// This provider manages authentication state across the entire Smart Trip AI app.
// It handles login, registration, Google Sign-In, biometric login, profile updates, and logout.

import 'package:flutter/material.dart';

import '../../../core/services/api_service.dart';
import '../../../core/services/google_auth_service.dart';
import '../../../core/services/storage_service.dart';

// ChangeNotifier class that stores the active user, JWT token, loading flag, and biometric preference.
class AuthProvider extends ChangeNotifier {
  // Tracks whether an authentication API request is currently in progress.
  bool _isLoading = false;
  bool get isLoading => _isLoading;

  // Holds the logged-in user's profile data map such as name, email, and avatar.
  Map<String, dynamic>? _user;
  Map<String, dynamic>? get user => _user;

  // Stores the active JWT Bearer token used for authenticated backend requests.
  String? _token;
  String? get token => _token;

  // Indicates whether fingerprint/face login is enabled for the current or last logged-in user.
  bool _biometricEnabled = false;
  bool get biometricEnabled => _biometricEnabled;

  // Temporarily remembers the password in memory so enabling biometrics in Profile can store it securely.
  String? _plainPassword;

  // Automatically loads any saved login session from local storage as soon as AuthProvider is created.
  AuthProvider() {
    _loadInitialState();
  }

  // Restores saved token, user info, and biometric status from device storage and refreshes from /auth/me.
  Future<void> _loadInitialState() async {
    // Read cached token and user profile from SharedPreferences.
    _token = await StorageService.getToken();
    _user = await StorageService.getUser();
    String? email =
        _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
    // Check biometric login preference for the most recent user email.
    if (email != null && email.trim().isNotEmpty) {
      await StorageService.saveLastUserEmail(email);
      _biometricEnabled = await StorageService.isBiometricEnabled(email);
      if (_biometricEnabled && _token != null) {
        await StorageService.saveBiometricSession(
          email,
          token: _token!,
          user: _user,
        );
      }
    }
    notifyListeners();

    // If a token exists, fetch the latest user profile from the server to keep local data in sync.
    if (_token != null) {
      try {
        final response = await ApiService.getMe(_token!);
        if (response['success'] == true && response['data'] is Map) {
          _user = Map<String, dynamic>.from(response['data'] as Map);
          await StorageService.saveUser(_user!);
          final refreshedEmail = _user?['email']?.toString();
          if (refreshedEmail != null && _biometricEnabled) {
            await StorageService.saveBiometricSession(
              refreshedEmail,
              token: _token!,
              user: _user,
            );
          }
          notifyListeners();
        }
      } catch (_) {}
    }
  }

  // Logs the user in with email and password and saves their session token to local and secure storage.
  Future<Map<String, dynamic>> login(String email, String password) async {
    _isLoading = true;
    notifyListeners();

    try {
      final normalizedEmail = email.trim().toLowerCase();
      // Send login request to the backend server.
      final response = await ApiService.login(
        email: normalizedEmail,
        password: password,
      );

      // When login succeeds, cache the user map, JWT token, and secure biometric credentials.
      if (response['success'] == true && response['data'] is Map) {
        final data = response['data'] as Map;
        if (data['user'] is Map) {
          _user = Map<String, dynamic>.from(data['user'] as Map);
          await StorageService.saveUser(_user!);
        }
        _token = data['token']?.toString();
        _plainPassword = password;

        final effectiveEmail =
            _user?['email']?.toString().trim().toLowerCase() ?? normalizedEmail;

        if (_token != null) {
          await StorageService.saveToken(_token!);
          await StorageService.saveLastUserEmail(effectiveEmail);
          await StorageService.saveSecurePassword(effectiveEmail, password);
          await StorageService.saveBiometricSession(
            effectiveEmail,
            token: _token!,
            user: _user,
          );

          _biometricEnabled = await StorageService.isBiometricEnabled(
            effectiveEmail,
          );
        }
      }

      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Logs the user in after a successful fingerprint/face scan using saved secure credentials or token.
  Future<Map<String, dynamic>> loginWithBiometrics() async {
    // Look up which email account last logged in on this phone.
    String? email = await StorageService.getLastUserEmail();
    if (email == null || email.isEmpty) {
      return {
        "success": false,
        "message": "Please log in with your email first",
      };
    }

    // If an encrypted password is saved, perform a fresh API login with email and password.
    String? password = await StorageService.getSecurePassword(email);
    if (password != null && password.isNotEmpty) {
      return await login(email, password);
    }

    // Otherwise fall back to the encrypted biometric session token (for example, Google Sign-In users).
    final savedToken = await StorageService.getBiometricToken(email);
    if (savedToken != null && savedToken.isNotEmpty) {
      _isLoading = true;
      notifyListeners();
      try {
        // Verify the saved token against /auth/me or load the cached biometric user profile.
        final meResponse = await ApiService.getMe(savedToken);
        if (meResponse['success'] == true && meResponse['data'] is Map) {
          _user = Map<String, dynamic>.from(meResponse['data'] as Map);
        } else {
          _user = await StorageService.getBiometricUser(email);
        }
        if (_user != null) {
          _token = savedToken;
          await StorageService.saveToken(savedToken);
          await StorageService.saveUser(_user!);
          await StorageService.saveLastUserEmail(email);
          _biometricEnabled = true;
          return {"success": true, "data": _user};
        }
      } catch (_) {
        // Offline fallback using the encrypted user profile stored on the device.
        final cachedUser = await StorageService.getBiometricUser(email);
        if (cachedUser != null) {
          _token = savedToken;
          _user = cachedUser;
          await StorageService.saveToken(savedToken);
          await StorageService.saveUser(_user!);
          _biometricEnabled = true;
          return {"success": true, "data": _user};
        }
      } finally {
        _isLoading = false;
        notifyListeners();
      }
    }

    return {
      "success": false,
      "message": "Biometrics not set up for this account",
    };
  }

  // Turns biometric login on or off in Profile settings and updates secure storage accordingly.
  Future<void> toggleBiometric(bool enabled) async {
    String? email =
        _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
    if (email != null && email.trim().isNotEmpty) {
      final normalizedEmail = email.trim().toLowerCase();
      await StorageService.saveLastUserEmail(normalizedEmail);
      await StorageService.setBiometricEnabled(normalizedEmail, enabled);
      _biometricEnabled = enabled;

      // When enabling biometrics, persist the current password and session token into secure storage.
      if (enabled) {
        if (_plainPassword != null && _plainPassword!.isNotEmpty) {
          await StorageService.saveSecurePassword(
            normalizedEmail,
            _plainPassword!,
          );
        }
        if (_token != null && _token!.isNotEmpty) {
          await StorageService.saveBiometricSession(
            normalizedEmail,
            token: _token!,
            user: _user,
          );
        }
      }
      notifyListeners();
    }
  }

  // Calls ApiService.sendOTP with normalized name and lowercase email while toggling isLoading.
  Future<Map<String, dynamic>> sendOTP(String name, String email) async {
    _isLoading = true;
    notifyListeners();
    try {
      return await ApiService.sendOTP(
        name: name.trim(),
        email: email.trim().toLowerCase(),
      );
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Verifies the registration OTP, creates the user account, and stores the returned login session.
  Future<Map<String, dynamic>> verifyAndRegister({
    required String name,
    required String email,
    required String password,
    required String otp,
  }) async {
    _isLoading = true;
    notifyListeners();
    try {
      final normalizedEmail = email.trim().toLowerCase();
      // Submit registration details and trimmed OTP code to the backend.
      final response = await ApiService.verifyAndRegister(
        name: name.trim(),
        email: normalizedEmail,
        password: password,
        otp: otp.trim(),
      );

      // Save the newly registered user's profile and JWT token so they are logged in immediately.
      if (response['success'] == true && response['data'] is Map) {
        final data = response['data'] as Map;
        if (data['user'] is Map) {
          _user = Map<String, dynamic>.from(data['user'] as Map);
          await StorageService.saveUser(_user!);
        } else {
          _user = Map<String, dynamic>.from(data);
          await StorageService.saveUser(_user!);
        }
        _token = data['token']?.toString();
        _plainPassword = password;
        if (_token != null) {
          await StorageService.saveToken(_token!);
          await StorageService.saveLastUserEmail(normalizedEmail);
          await StorageService.saveSecurePassword(normalizedEmail, password);
          await StorageService.saveBiometricSession(
            normalizedEmail,
            token: _token!,
            user: _user,
          );
          _biometricEnabled = await StorageService.isBiometricEnabled(
            normalizedEmail,
          );
        }
      }

      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Logs in or registers a Google account via the backend and saves the returned JWT session.
  Future<Map<String, dynamic>> googleLogin({
    required String name,
    required String email,
    required String googleId,
  }) async {
    _isLoading = true;
    notifyListeners();
    try {
      final normalizedEmail = email.trim().toLowerCase();
      // Send Google profile info to /auth/google-login.
      final response = await ApiService.googleLogin(
        name: name,
        email: normalizedEmail,
        googleId: googleId,
      );

      // Store the returned user profile, JWT token, and biometric session backup.
      if (response['success'] == true && response['data'] is Map) {
        final data = response['data'] as Map;
        if (data['user'] is Map) {
          _user = Map<String, dynamic>.from(data['user'] as Map);
          await StorageService.saveUser(_user!);
        }
        _token = data['token']?.toString();
        if (_token != null) {
          await StorageService.saveToken(_token!);
          await StorageService.saveLastUserEmail(normalizedEmail);
          await StorageService.saveBiometricSession(
            normalizedEmail,
            token: _token!,
            user: _user,
          );
          _biometricEnabled = await StorageService.isBiometricEnabled(
            normalizedEmail,
          );
        }
      }

      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Requests a password reset OTP email for a forgotten password using normalized lowercase email.
  Future<Map<String, dynamic>> forgotPassword(String email) async {
    _isLoading = true;
    notifyListeners();
    try {
      return await ApiService.forgotPassword(email: email.trim().toLowerCase());
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Resets the user's password on the backend using the emailed 6-digit OTP code.
  Future<Map<String, dynamic>> resetPassword({
    required String email,
    required String otp,
    required String password,
  }) async {
    _isLoading = true;
    notifyListeners();
    try {
      return await ApiService.resetPassword(
        email: email.trim().toLowerCase(),
        otp: otp.trim(),
        password: password,
      );
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Updates the logged-in user's profile details on the backend and refreshes cached local storage.
  Future<Map<String, dynamic>> updateProfile(
    Map<String, dynamic> updates,
  ) async {
    if (_token == null) {
      return {"success": false, "message": "Not authenticated"};
    }
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.updateProfile(
        token: _token!,
        data: updates,
      );
      // Merge updated fields into _user and persist them to SharedPreferences and biometric storage.
      if (response['success'] == true && response['data'] is Map) {
        _user = <String, dynamic>{
          ...?_user,
          ...Map<String, dynamic>.from(response['data'] as Map),
        };
        await StorageService.saveUser(_user!);
      } else {
        _user = <String, dynamic>{...?_user, ...updates};
        await StorageService.saveUser(_user!);
      }
      final email = _user?['email']?.toString();
      if (email != null && _biometricEnabled && _token != null) {
        await StorageService.saveBiometricSession(
          email,
          token: _token!,
          user: _user,
        );
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Changes the user's password and updates the encrypted password stored for biometric login.
  Future<Map<String, dynamic>> changePassword({
    required String currentPassword,
    required String newPassword,
  }) async {
    if (_token == null) {
      return {"success": false, "message": "Not authenticated"};
    }
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.changePassword(
        token: _token!,
        currentPassword: currentPassword,
        newPassword: newPassword,
      );
      // Update the saved secure password if the backend accepted the password change.
      if (response['success'] == true) {
        _plainPassword = newPassword;
        final email = _user?['email']?.toString();
        if (email != null) {
          await StorageService.saveSecurePassword(email, newPassword);
        }
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Deactivates the user's account on the server and logs them out locally if successful.
  Future<Map<String, dynamic>> deactivateAccount() async {
    if (_token == null) {
      return {"success": false, "message": "Not authenticated"};
    }
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.deactivateAccount(token: _token!);
      if (response['success'] == true) {
        await logout();
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Clears the active token and user state on logout while keeping biometric preference for next login.
  Future<void> logout() async {
    final lastEmail =
        _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
    _user = null;
    _token = null;
    _plainPassword = null;
    await StorageService.clearToken();
    try {
      await GoogleAuthService().signOut();
    } catch (_) {}
    if (lastEmail != null && lastEmail.trim().isNotEmpty) {
      await StorageService.saveLastUserEmail(lastEmail);
      _biometricEnabled = await StorageService.isBiometricEnabled(lastEmail);
    }
    notifyListeners();
  }
}
