import 'package:flutter/material.dart';
import '../../../core/services/api_service.dart';
import '../models/trip_model.dart';

class TripProvider extends ChangeNotifier {
  bool _isLoading = false;
  bool get isLoading => _isLoading;
  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  List<dynamic> _userTrips = [];
  List<dynamic> get userTrips => _userTrips;

  Future<void> fetchUserTrips(String token) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final response = await ApiService.getTrips(token);
      if (response['success'] == true) {
        _userTrips = response['data'];
      } else {
        _errorMessage =
            response['message']?.toString() ?? 'Could not load trips.';
      }
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> generateTrip(
    Map<String, dynamic> request,
    String token,
  ) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final response = await ApiService.generateTrip(
        request: request,
        token: token,
      );
      if (response['success'] == true &&
          response['data'] is Map<String, dynamic>) {
        final trip = TripModel.fromJson(
          response['data'] as Map<String, dynamic>,
        ).toJson();
        _userTrips.removeWhere((existing) => existing['_id'] == trip['_id']);
        _userTrips.insert(0, trip);
        response['data'] = trip;
      } else {
        _errorMessage =
            response['message']?.toString() ?? 'Trip generation failed.';
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> saveGeneratedTrip(
    Map<String, dynamic> tripData,
    String token,
  ) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.saveTrip(tripData, token);
      if (response['success'] == true) {
        _userTrips.insert(0, response['data']);
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> updateTrip(
    String tripId,
    Map<String, dynamic> tripData,
    String token,
  ) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.updateTrip(tripId, tripData, token);
      if (response['success'] == true) {
        final index = _userTrips.indexWhere((t) => t['_id'] == tripId);
        if (index != -1) {
          _userTrips[index] = response['data'];
        }
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> deleteTrip(
    String tripId,
    String token,
  ) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.deleteTrip(tripId, token);
      if (response['success'] == true) {
        _userTrips.removeWhere((t) => t['_id'] == tripId);
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
