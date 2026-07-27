import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class StorageService {
  static const String _tokenKey = 'auth_token';
  static const String _lastUserEmailKey = 'last_user_email';
  static const String _biometricPrefix = 'biometric_enabled_';
  static const String _passwordPrefix = 'secure_password_';

  static final _secureStorage = const FlutterSecureStorage();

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
  }

  static Future<void> saveLastUserEmail(String email) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_lastUserEmailKey, email);
  }

  static Future<String?> getLastUserEmail() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_lastUserEmailKey);
  }

  static Future<void> setBiometricEnabled(String email, bool enabled) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('$_biometricPrefix$email', enabled);
    if (!enabled) {
      await _secureStorage.delete(key: '$_passwordPrefix$email');
    }
  }

  static Future<bool> isBiometricEnabled(String email) async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getBool('$_biometricPrefix$email') ?? false;
  }

  static Future<void> saveSecurePassword(String email, String password) async {
    await _secureStorage.write(key: '$_passwordPrefix$email', value: password);
  }

  static Future<String?> getSecurePassword(String email) async {
    return await _secureStorage.read(key: '$_passwordPrefix$email');
  }
}
