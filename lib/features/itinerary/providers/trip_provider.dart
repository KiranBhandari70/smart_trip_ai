import 'package:flutter/material.dart';
import '../../../core/services/api_service.dart';

class TripProvider extends ChangeNotifier {
  bool _isLoading = false;
  bool get isLoading => _isLoading;

  List<dynamic> _userTrips = [];
  List<dynamic> get userTrips => _userTrips;

  Future<void> fetchUserTrips(String token) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.getTrips(token);
      if (response['success'] == true) {
        _userTrips = response['data'];
      }
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> saveGeneratedTrip(Map<String, dynamic> tripData, String token) async {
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

  Future<Map<String, dynamic>> updateTrip(String tripId, Map<String, dynamic> tripData, String token) async {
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
}
