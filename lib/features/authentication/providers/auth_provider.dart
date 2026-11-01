import 'package:flutter/material.dart';

import '../../../core/services/api_service.dart';
import '../../../core/services/storage_service.dart';

class AuthProvider extends ChangeNotifier {
  bool _isLoading = false;
  bool get isLoading => _isLoading;

  Map<String, dynamic>? _user;
  Map<String, dynamic>? get user => _user;

  String? _token;
  String? get token => _token;

  bool _biometricEnabled = false;
  bool get biometricEnabled => _biometricEnabled;

  String? _plainPassword;

  AuthProvider() {
    _loadInitialState();
  }

  Future<void> _loadInitialState() async {
    _token = await StorageService.getToken();
    _user = await StorageService.getUser();
    String? email = _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
    if (email != null) {
      _biometricEnabled = await StorageService.isBiometricEnabled(email);
    }
    notifyListeners();

    if (_token != null) {
      try {
        final response = await ApiService.getMe(_token!);
        if (response['success'] == true && response['data'] is Map) {
          _user = Map<String, dynamic>.from(response['data'] as Map);
          await StorageService.saveUser(_user!);
          notifyListeners();
        }
      } catch (_) {}
    }
  }

  Future<Map<String, dynamic>> login(String email, String password) async {
    _isLoading = true;
    notifyListeners();

    try {
      final response = await ApiService.login(email: email, password: password);

      if (response['success'] == true && response['data'] is Map) {
        final data = response['data'] as Map;
        if (data['user'] is Map) {
          _user = Map<String, dynamic>.from(data['user'] as Map);
          await StorageService.saveUser(_user!);
        }
        _token = data['token']?.toString();
        _plainPassword = password;

        if (_token != null) {
          await StorageService.saveToken(_token!);
          await StorageService.saveLastUserEmail(email);

          bool biometricEnabled = await StorageService.isBiometricEnabled(email);
          if (biometricEnabled) {
            await StorageService.saveSecurePassword(email, password);
          }

          _biometricEnabled = biometricEnabled;
        }
      }

      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> loginWithBiometrics() async {
    String? email = await StorageService.getLastUserEmail();
    if (email == null || email.isEmpty) {
      return {"success": false, "message": "Please log in with your email first"};
    }

    String? password = await StorageService.getSecurePassword(email);
    if (password == null || password.isEmpty) {
      return {"success": false, "message": "Biometrics not set up for this account"};
    }

    return await login(email, password);
  }

  Future<void> toggleBiometric(bool enabled) async {
    String? email = _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
    if (email != null) {
      await StorageService.setBiometricEnabled(email, enabled);
      _biometricEnabled = enabled;

      if (enabled && _plainPassword != null) {
        await StorageService.saveSecurePassword(email, _plainPassword!);
      }
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> sendOTP(String name, String email) async {
    _isLoading = true;
    notifyListeners();
    try {
      return await ApiService.sendOTP(name: name, email: email);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> verifyAndRegister({
    required String name,
    required String email,
    required String password,
    required String otp,
  }) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.verifyAndRegister(
        name: name,
        email: email,
        password: password,
        otp: otp,
      );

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
        if (_token != null) {
          await StorageService.saveToken(_token!);
          await StorageService.saveLastUserEmail(email);
          _biometricEnabled = await StorageService.isBiometricEnabled(email);
        }
      }

      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> googleLogin({
    required String name,
    required String email,
    required String googleId,
  }) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.googleLogin(
        name: name,
        email: email,
        googleId: googleId,
      );

      if (response['success'] == true && response['data'] is Map) {
        final data = response['data'] as Map;
        if (data['user'] is Map) {
          _user = Map<String, dynamic>.from(data['user'] as Map);
          await StorageService.saveUser(_user!);
        }
        _token = data['token']?.toString();
        if (_token != null) {
          await StorageService.saveToken(_token!);
          await StorageService.saveLastUserEmail(email);
          _biometricEnabled = await StorageService.isBiometricEnabled(email);
        }
      }

      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> forgotPassword(String email) async {
    _isLoading = true;
    notifyListeners();
    try {
      return await ApiService.forgotPassword(email: email);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> resetPassword({
    required String email,
    required String otp,
    required String password,
  }) async {
    _isLoading = true;
    notifyListeners();
    try {
      return await ApiService.resetPassword(
        email: email,
        otp: otp,
        password: password,
      );
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> logout() async {
    _user = null;
    _token = null;
    _plainPassword = null;
    await StorageService.clearToken();
    notifyListeners();
  }
}
