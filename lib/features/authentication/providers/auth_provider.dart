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
    String? email =
        _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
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

  Future<Map<String, dynamic>> login(String email, String password) async {
    _isLoading = true;
    notifyListeners();

    try {
      final normalizedEmail = email.trim().toLowerCase();
      final response = await ApiService.login(
        email: normalizedEmail,
        password: password,
      );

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
          // Always store secure credentials for this account so enabling
          // Biometric Login later in Profile works without re-logging in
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

  Future<Map<String, dynamic>> loginWithBiometrics() async {
    String? email = await StorageService.getLastUserEmail();
    if (email == null || email.isEmpty) {
      return {
        "success": false,
        "message": "Please log in with your email first",
      };
    }

    // 1. Try stored password first for a fresh token
    String? password = await StorageService.getSecurePassword(email);
    if (password != null && password.isNotEmpty) {
      return await login(email, password);
    }

    // 2. Fallback to stored biometric session token (e.g., when biometrics was
    // enabled in Profile during an already-active session or Google sign-in)
    final savedToken = await StorageService.getBiometricToken(email);
    if (savedToken != null && savedToken.isNotEmpty) {
      _isLoading = true;
      notifyListeners();
      try {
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

  Future<void> toggleBiometric(bool enabled) async {
    String? email =
        _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
    if (email != null && email.trim().isNotEmpty) {
      final normalizedEmail = email.trim().toLowerCase();
      await StorageService.saveLastUserEmail(normalizedEmail);
      await StorageService.setBiometricEnabled(normalizedEmail, enabled);
      _biometricEnabled = enabled;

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
      final normalizedEmail = email.trim().toLowerCase();
      final response = await ApiService.verifyAndRegister(
        name: name,
        email: normalizedEmail,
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

  Future<Map<String, dynamic>> googleLogin({
    required String name,
    required String email,
    required String googleId,
  }) async {
    _isLoading = true;
    notifyListeners();
    try {
      final normalizedEmail = email.trim().toLowerCase();
      final response = await ApiService.googleLogin(
        name: name,
        email: normalizedEmail,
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
      if (response['success'] == true && response['data'] is Map) {
        _user = <String, dynamic>{
          ...?_user,
          ...Map<String, dynamic>.from(response['data'] as Map),
        };
        await StorageService.saveUser(_user!);
      } else {
        // Persist locally as fallback so UI remains responsive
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

  Future<void> logout() async {
    final lastEmail =
        _user?['email']?.toString() ?? await StorageService.getLastUserEmail();
    _user = null;
    _token = null;
    _plainPassword = null;
    await StorageService.clearToken();
    if (lastEmail != null && lastEmail.trim().isNotEmpty) {
      await StorageService.saveLastUserEmail(lastEmail);
      _biometricEnabled = await StorageService.isBiometricEnabled(lastEmail);
    }
    notifyListeners();
  }
}
