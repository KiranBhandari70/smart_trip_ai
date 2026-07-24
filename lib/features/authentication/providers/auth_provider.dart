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

  AuthProvider() {
    _loadToken();
  }

  Future<void> _loadToken() async {
    _token = await StorageService.getToken();
    notifyListeners();
  }

  Future<Map<String, dynamic>> login(String email, String password) async {
    _isLoading = true;
    notifyListeners();

    try {
      final response = await ApiService.login(email: email, password: password);
      
      if (response['success'] == true) {
        _user = response['data']['user'];
        _token = response['data']['token'];
        if (_token != null) {
          await StorageService.saveToken(_token!);
        }
      }
      
      return response;
    } finally {
      _isLoading = false;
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

      if (response['success'] == true && response['data'] != null) {
        _user = response['data']['user'];
        _token = response['data']['token'];
        if (_token != null) {
          await StorageService.saveToken(_token!);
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

      if (response['success'] == true && response['data'] != null) {
        _user = response['data']['user'];
        _token = response['data']['token'];
        if (_token != null) {
          await StorageService.saveToken(_token!);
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
    await StorageService.clearToken();
    notifyListeners();
  }
}
