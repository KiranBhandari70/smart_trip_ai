// State management provider for user trip itineraries in Smart Trip AI.
// Handles fetching saved trips, generating AI itineraries, saving, updating, and deleting trips via ApiService.

import 'package:flutter/material.dart';
import '../../../core/services/api_service.dart';
import '../models/trip_model.dart';

// ChangeNotifier that stores the user's saved trips list, loading flag, and latest error message.
class TripProvider extends ChangeNotifier {
  bool _isLoading = false;
  // Indicates whether a trip network request is currently running.
  bool get isLoading => _isLoading;
  String? _errorMessage;
  // Stores any error message returned from the last failed trip operation.
  String? get errorMessage => _errorMessage;

  List<dynamic> _userTrips = [];
  // Returns the in-memory list of trips belonging to the signed-in user.
  List<dynamic> get userTrips => _userTrips;

  // Loads all saved trips for the authenticated user from the backend API.
  Future<void> fetchUserTrips(String token) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final response = await ApiService.getTrips(token);
      if (response['success'] == true && response['data'] is List) {
        _userTrips = List<dynamic>.from(response['data'] as List);
      } else {
        _errorMessage =
            response['message']?.toString() ?? 'Could not load trips.';
      }
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Sends trip preferences to the AI planner endpoint and prepends the generated itinerary to userTrips.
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
      // Normalize the returned trip JSON and insert it at the top of the user's trip list.
      if (response['success'] == true &&
          response['data'] is Map<String, dynamic>) {
        final trip = TripModel.fromJson(
          response['data'] as Map<String, dynamic>,
        ).toJson();
        _userTrips.removeWhere(
          (existing) => existing is Map && existing['_id'] == trip['_id'],
        );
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

  // Saves a newly generated trip to the user's profile in MongoDB and updates local state.
  Future<Map<String, dynamic>> saveGeneratedTrip(
    Map<String, dynamic> tripData,
    String token,
  ) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.saveTrip(tripData, token);
      // Deduplicate by _id and place the newly saved trip at the front of _userTrips.
      if (response['success'] == true && response['data'] is Map) {
        final saved = Map<String, dynamic>.from(response['data'] as Map);
        final savedId = saved['_id']?.toString();
        if (savedId != null) {
          _userTrips.removeWhere(
            (existing) =>
                existing is Map && existing['_id']?.toString() == savedId,
          );
        }
        _userTrips.insert(0, saved);
        response['data'] = saved;
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Updates an existing saved trip by its ID and refreshes the matching entry in _userTrips.
  Future<Map<String, dynamic>> updateTrip(
    String tripId,
    Map<String, dynamic> tripData,
    String token,
  ) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.updateTrip(tripId, tripData, token);
      // Replace the old version in _userTrips or insert at index 0 if not yet listed.
      if (response['success'] == true && response['data'] is Map) {
        final updated = Map<String, dynamic>.from(response['data'] as Map);
        final targetId = updated['_id']?.toString() ?? tripId;
        final index = _userTrips.indexWhere(
          (t) => t is Map && t['_id']?.toString() == targetId,
        );
        if (index != -1) {
          _userTrips[index] = updated;
        } else {
          _userTrips.insert(0, updated);
        }
        response['data'] = updated;
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Deletes a saved trip from the backend and removes it from the local _userTrips list.
  Future<Map<String, dynamic>> deleteTrip(
    String tripId,
    String token,
  ) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await ApiService.deleteTrip(tripId, token);
      if (response['success'] == true) {
        _userTrips.removeWhere(
          (t) => t is Map && t['_id']?.toString() == tripId,
        );
      }
      return response;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Clears cached in-memory user trips and error messages on logout.
  void clearState() {
    _userTrips = [];
    _errorMessage = null;
    _isLoading = false;
    notifyListeners();
  }
}
