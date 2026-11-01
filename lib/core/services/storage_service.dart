import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class StorageService {
  static const String _tokenKey = 'auth_token';
  static const String _userKey = 'auth_user';
  static const String _lastUserEmailKey = 'last_user_email';
  static const String _biometricPrefix = 'biometric_enabled_';
  static const String _passwordPrefix = 'secure_password_';
  static const String _biometricTokenPrefix = 'biometric_token_';
  static const String _biometricUserPrefix = 'biometric_user_';

  static const _secureStorage = FlutterSecureStorage();

  static String _norm(String email) => email.trim().toLowerCase();

  static Future<void> saveToken(String token) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
  }

  static Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  static Future<void> clearToken() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
  }

  static Future<void> saveUser(Map<String, dynamic> user) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_userKey, jsonEncode(user));
    final email = user['email']?.toString();
    if (email != null && email.trim().isNotEmpty) {
      await saveLastUserEmail(email);
    }
  }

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

  static Future<void> saveLastUserEmail(String email) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_lastUserEmailKey, _norm(email));
  }

  static Future<String?> getLastUserEmail() async {
    final prefs = await SharedPreferences.getInstance();
    final stored = prefs.getString(_lastUserEmailKey);
    return stored?.trim().toLowerCase();
  }

  static Future<void> setBiometricEnabled(String email, bool enabled) async {
    final keyEmail = _norm(email);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('$_biometricPrefix$keyEmail', enabled);
    // Also set raw email key for backward compatibility
    if (email.trim() != keyEmail) {
      await prefs.setBool('$_biometricPrefix${email.trim()}', enabled);
    }
    if (!enabled) {
      await _secureStorage.delete(key: '$_passwordPrefix$keyEmail');
      await _secureStorage.delete(key: '$_biometricTokenPrefix$keyEmail');
      await _secureStorage.delete(key: '$_biometricUserPrefix$keyEmail');
    }
  }

  static Future<bool> isBiometricEnabled(String email) async {
    final keyEmail = _norm(email);
    final prefs = await SharedPreferences.getInstance();
    return prefs.getBool('$_biometricPrefix$keyEmail') ??
        prefs.getBool('$_biometricPrefix${email.trim()}') ??
        false;
  }

  static Future<void> saveSecurePassword(String email, String password) async {
    final keyEmail = _norm(email);
    await _secureStorage.write(key: '$_passwordPrefix$keyEmail', value: password);
  }

  static Future<String?> getSecurePassword(String email) async {
    final keyEmail = _norm(email);
    return await _secureStorage.read(key: '$_passwordPrefix$keyEmail') ??
        await _secureStorage.read(key: '$_passwordPrefix${email.trim()}');
  }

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

  static Future<String?> getBiometricToken(String email) async {
    final keyEmail = _norm(email);
    return await _secureStorage.read(key: '$_biometricTokenPrefix$keyEmail') ??
        await _secureStorage.read(key: '$_biometricTokenPrefix${email.trim()}');
  }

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
