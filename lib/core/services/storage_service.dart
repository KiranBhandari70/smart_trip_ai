// This service manages local persistence of user sessions, preferences, and biometric credentials.
// It uses SharedPreferences for lightweight session keys and FlutterSecureStorage for encrypted secrets.

import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

// Static helper class for reading and writing tokens, user profiles, and biometric login data on device.
class StorageService {
  // Key names and prefixes used to store session data and per-email biometric secrets.
  static const String _tokenKey = 'auth_token';
  static const String _userKey = 'auth_user';
  static const String _lastUserEmailKey = 'last_user_email';
  static const String _biometricPrefix = 'biometric_enabled_';
  static const String _passwordPrefix = 'secure_password_';
  static const String _biometricTokenPrefix = 'biometric_token_';
  static const String _biometricUserPrefix = 'biometric_user_';

  // Encrypted key-value storage instance backed by Android Keystore or iOS Keychain.
  static const _secureStorage = FlutterSecureStorage();

  // Normalizes an email address by trimming whitespace and converting it to lowercase.
  static String _norm(String email) => email.trim().toLowerCase();

  // Saves the user's JWT authentication token to SharedPreferences so they stay logged in.
  static Future<void> saveToken(String token) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
  }

  // Reads the stored JWT token when the app starts up, or returns null if logged out.
  static Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  // Removes both the active JWT token and cached user profile during logout.
  static Future<void> clearToken() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
  }

  // Saves the user profile map as a JSON string and remembers their email for biometric login.
  static Future<void> saveUser(Map<String, dynamic> user) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_userKey, jsonEncode(user));
    final email = user['email']?.toString();
    if (email != null && email.trim().isNotEmpty) {
      await saveLastUserEmail(email);
    }
  }

  // Reads and decodes the cached user profile map from SharedPreferences.
  static Future<Map<String, dynamic>?> getUser() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_userKey);
    if (raw == null || raw.isEmpty) return null;
    try {
      final decoded = jsonDecode(raw);
      if (decoded is Map) {
        return Map<String, dynamic>.from(decoded);
      }
    } catch (_) {}
    return null;
  }

  // Stores the last logged-in user's normalized email so biometric login knows which account to use.
  static Future<void> saveLastUserEmail(String email) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_lastUserEmailKey, _norm(email));
  }

  // Retrieves the most recently used email address in lowercase format.
  static Future<String?> getLastUserEmail() async {
    final prefs = await SharedPreferences.getInstance();
    final stored = prefs.getString(_lastUserEmailKey);
    return stored?.trim().toLowerCase();
  }

  // Enables or disables biometric login for an email and deletes stored secrets when turned off.
  static Future<void> setBiometricEnabled(String email, bool enabled) async {
    final keyEmail = _norm(email);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('$_biometricPrefix$keyEmail', enabled);
    if (email.trim() != keyEmail) {
      await prefs.setBool('$_biometricPrefix${email.trim()}', enabled);
    }
    // Wipe saved encrypted password, token, and user cache when biometric login is disabled.
    if (!enabled) {
      await _secureStorage.delete(key: '$_passwordPrefix$keyEmail');
      await _secureStorage.delete(key: '$_biometricTokenPrefix$keyEmail');
      await _secureStorage.delete(key: '$_biometricUserPrefix$keyEmail');
    }
  }

  // Checks whether fingerprint or face login is currently turned on for the given email.
  static Future<bool> isBiometricEnabled(String email) async {
    final keyEmail = _norm(email);
    final prefs = await SharedPreferences.getInstance();
    return prefs.getBool('$_biometricPrefix$keyEmail') ??
        prefs.getBool('$_biometricPrefix${email.trim()}') ??
        false;
  }

  // Encrypts and saves the user's password in secure storage for seamless biometric re-login.
  static Future<void> saveSecurePassword(String email, String password) async {
    final keyEmail = _norm(email);
    await _secureStorage.write(key: '$_passwordPrefix$keyEmail', value: password);
  }

  // Reads the encrypted password associated with the given email from secure storage.
  static Future<String?> getSecurePassword(String email) async {
    final keyEmail = _norm(email);
    return await _secureStorage.read(key: '$_passwordPrefix$keyEmail') ??
        await _secureStorage.read(key: '$_passwordPrefix${email.trim()}');
  }

  // Stores an encrypted backup of the JWT token and user map for accounts like Google Sign-In.
  static Future<void> saveBiometricSession(
    String email, {
    required String token,
    Map<String, dynamic>? user,
  }) async {
    final keyEmail = _norm(email);
    await _secureStorage.write(
      key: '$_biometricTokenPrefix$keyEmail',
      value: token,
    );
    if (user != null) {
      await _secureStorage.write(
        key: '$_biometricUserPrefix$keyEmail',
        value: jsonEncode(user),
      );
    }
  }

  // Reads the encrypted biometric backup token for the given email address.
  static Future<String?> getBiometricToken(String email) async {
    final keyEmail = _norm(email);
    return await _secureStorage.read(key: '$_biometricTokenPrefix$keyEmail') ??
        await _secureStorage.read(key: '$_biometricTokenPrefix${email.trim()}');
  }

  // Reads and decodes the encrypted biometric user profile backup from secure storage.
  static Future<Map<String, dynamic>?> getBiometricUser(String email) async {
    final keyEmail = _norm(email);
    final raw =
        await _secureStorage.read(key: '$_biometricUserPrefix$keyEmail') ??
        await _secureStorage.read(key: '$_biometricUserPrefix${email.trim()}');
    if (raw == null || raw.isEmpty) return null;
    try {
      final decoded = jsonDecode(raw);
      if (decoded is Map) {
        return Map<String, dynamic>.from(decoded);
      }
    } catch (_) {}
    return null;
  }
}
