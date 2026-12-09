// This service handles all HTTP communication between the Flutter app and the Node.js backend API.
// It provides static methods for authentication, user profile updates, and trip CRUD operations.

import 'dart:convert';
import 'package:http/http.dart' as http;
import '../constants/api_constants.dart';
import '../../features/itinerary/models/trip_model.dart';

// Central networking helper class that sends JSON requests and parses backend responses safely.
class ApiService {
  static const Duration _authTimeout = Duration(seconds: 60);

  // Formats network and timeout exceptions into clear user-facing messages.
  static Map<String, dynamic> _connectionError(
    Object error, {
    String prefix = 'Connection failed',
  }) {
    final raw = error.toString();
    if (raw.contains('TimeoutException')) {
      return {
        "success": false,
        "message":
            "The server took too long to respond. If the cloud server is waking up, please try again in a few seconds.",
      };
    }
    return {"success": false, "message": "$prefix: $error"};
  }

  // Safely converts raw HTTP response text into a Dart Map and handles malformed server replies.
  static Map<String, dynamic> _decodeResponse(http.Response response) {
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic>) {
        return decoded;
      }
      return {
        "success": false,
        "message": "Invalid response format (${response.statusCode}).",
      };
    } catch (_) {
      if (response.statusCode == 502 ||
          response.statusCode == 503 ||
          response.statusCode == 504) {
        return {
          "success": false,
          "message":
              "Server is waking up or temporarily unavailable (${response.statusCode}). Please try again.",
        };
      }
      return {
        "success": false,
        "message": "Server error (${response.statusCode}).",
      };
    }
  }

  // Sends a POST request to email a 6-digit verification OTP during new user registration.
  static Future<Map<String, dynamic>> sendOTP({
    required String name,
    required String email,
  }) async {
    try {
      // Call the /auth/send-otp endpoint with the user's trimmed name and normalized email address.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}/auth/send-otp"),
            headers: {"Content-Type": "application/json"},
            body: jsonEncode({
              "name": name.trim(),
              "email": email.trim().toLowerCase(),
            }),
          )
          .timeout(_authTimeout);
      return _decodeResponse(response);
    } catch (e) {
      return _connectionError(e);
    }
  }

  // Verifies the user's 6-digit OTP and creates their new account in the database.
  static Future<Map<String, dynamic>> verifyAndRegister({
    required String name,
    required String email,
    required String password,
    required String otp,
  }) async {
    try {
      // Send registration details along with the entered OTP to /auth/verify-otp.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}/auth/verify-otp"),
            headers: {"Content-Type": "application/json"},
            body: jsonEncode({
              "name": name.trim(),
              "email": email.trim().toLowerCase(),
              "password": password,
              "otp": otp.trim(),
            }),
          )
          .timeout(_authTimeout);
      return _decodeResponse(response);
    } catch (e) {
      return _connectionError(e);
    }
  }

  // Requests a password-reset OTP to be sent to the user's registered email address.
  static Future<Map<String, dynamic>> forgotPassword({
    required String email,
  }) async {
    try {
      // Post the normalized email address to /auth/forgot-password so the backend emails a reset code.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}/auth/forgot-password"),
            headers: {"Content-Type": "application/json"},
            body: jsonEncode({"email": email.trim().toLowerCase()}),
          )
          .timeout(_authTimeout);
      return _decodeResponse(response);
    } catch (e) {
      return _connectionError(e);
    }
  }

  // Submits the email, reset OTP, and new password to update a forgotten password.
  static Future<Map<String, dynamic>> resetPassword({
    required String email,
    required String otp,
    required String password,
  }) async {
    try {
      // Send the OTP code and new password to /auth/reset-password for verification.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}/auth/reset-password"),
            headers: {"Content-Type": "application/json"},
            body: jsonEncode({
              "email": email.trim().toLowerCase(),
              "otp": otp.trim(),
              "password": password,
            }),
          )
          .timeout(_authTimeout);
      return _decodeResponse(response);
    } catch (e) {
      return _connectionError(e);
    }
  }

  // Logs an existing user in with email and password and returns their JWT token and profile.
  static Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    try {
      // Send login credentials to /auth/login and decode the JSON response.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}${ApiConstants.login}"),
            headers: {"Content-Type": "application/json"},
            body: jsonEncode({
              "email": email.trim().toLowerCase(),
              "password": password,
            }),
          )
          .timeout(_authTimeout);
      return _decodeResponse(response);
    } catch (e) {
      return _connectionError(e);
    }
  }

  // Authenticates or registers a user on the backend using their Google account details.
  static Future<Map<String, dynamic>> googleLogin({
    required String name,
    required String email,
    required String googleId,
  }) async {
    try {
      // Post the Google display name, email, and unique Google ID with a 30-second timeout.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}${ApiConstants.googleLogin}"),
            headers: {"Content-Type": "application/json"},
            body: jsonEncode({
              "name": name,
              "email": email,
              "googleId": googleId,
            }),
          )
          .timeout(const Duration(seconds: 30));
      return _decodeResponse(response);
    } catch (e) {
      return {"success": false, "message": "Connection failed: $e"};
    }
  }

  // Fetches the currently logged-in user's fresh profile details using their JWT Bearer token.
  static Future<Map<String, dynamic>> getMe(String token) async {
    return await get(endpoint: ApiConstants.me, token: token);
  }

  // Sends updated profile fields such as name or avatar preferences to the backend.
  static Future<Map<String, dynamic>> updateProfile({
    required String token,
    required Map<String, dynamic> data,
  }) async {
    try {
      // Perform an authenticated PUT request to /auth/profile with the updated user map.
      final response = await http
          .put(
            Uri.parse("${ApiConstants.baseUrl}/auth/profile"),
            headers: {
              "Content-Type": "application/json",
              "Authorization": "Bearer $token",
            },
            body: jsonEncode(data),
          )
          .timeout(const Duration(seconds: 30));
      return _decodeResponse(response);
    } catch (e) {
      return {"success": false, "message": "Profile update failed: $e"};
    }
  }

  // Updates the logged-in user's password after verifying their current password on the server.
  static Future<Map<String, dynamic>> changePassword({
    required String token,
    required String currentPassword,
    required String newPassword,
  }) async {
    try {
      // Send current and new passwords via PUT to /auth/change-password with Bearer auth.
      final response = await http
          .put(
            Uri.parse("${ApiConstants.baseUrl}/auth/change-password"),
            headers: {
              "Content-Type": "application/json",
              "Authorization": "Bearer $token",
            },
            body: jsonEncode({
              "currentPassword": currentPassword,
              "newPassword": newPassword,
            }),
          )
          .timeout(const Duration(seconds: 30));
      return _decodeResponse(response);
    } catch (e) {
      return {"success": false, "message": "Password update failed: $e"};
    }
  }

  // Requests permanent deactivation of the currently logged-in user's account.
  static Future<Map<String, dynamic>> deactivateAccount({
    required String token,
  }) async {
    try {
      // Send an authenticated POST request to /auth/deactivate-account.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}/auth/deactivate-account"),
            headers: {
              "Content-Type": "application/json",
              "Authorization": "Bearer $token",
            },
          )
          .timeout(const Duration(seconds: 30));
      return _decodeResponse(response);
    } catch (e) {
      return {"success": false, "message": "Account deactivation failed: $e"};
    }
  }

  // Generic helper method for making authenticated or public HTTP GET requests.
  static Future<Map<String, dynamic>> get({
    required String endpoint,
    String? token,
  }) async {
    try {
      // Attach the Bearer token header when provided and wait up to 120 seconds for a reply.
      final response = await http
          .get(
            Uri.parse("${ApiConstants.baseUrl}$endpoint"),
            headers: {
              "Content-Type": "application/json",
              if (token != null) "Authorization": "Bearer $token",
            },
          )
          .timeout(const Duration(seconds: 120));

      return _decodeResponse(response);
    } catch (e) {
      return {
        "success": false,
        "message": "Connection failed or timed out: $e",
      };
    }
  }

  // Generic helper method for making HTTP POST requests with a JSON body and optional JWT token.
  static Future<Map<String, dynamic>> post({
    required String endpoint,
    required Map<String, dynamic> body,
    String? token,
  }) async {
    try {
      // Encode the body map as JSON and include the Authorization header if logged in.
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}$endpoint"),
            headers: {
              "Content-Type": "application/json",
              if (token != null) "Authorization": "Bearer $token",
            },
            body: jsonEncode(body),
          )
          .timeout(const Duration(seconds: 30));

      return _decodeResponse(response);
    } catch (e) {
      return {
        "success": false,
        "message": "Connection failed or timed out: $e",
      };
    }
  }

  // Sends trip preferences to the AI trip generator endpoint and normalizes the returned itinerary.
  static Future<Map<String, dynamic>> generateTrip({
    required Map<String, dynamic> request,
    required String token,
  }) async {
    try {
      // Allow up to 180 seconds because the AI agent builds a detailed day-by-day travel plan.
      final response = await http
          .post(
            Uri.parse('${ApiConstants.baseUrl}${ApiConstants.generateTrip}'),
            headers: {
              'Content-Type': 'application/json',
              'Authorization': 'Bearer $token',
            },
            body: jsonEncode(request),
          )
          .timeout(const Duration(seconds: 180));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        return {
          'success': false,
          'message': 'The server returned an invalid response.',
        };
      }
      // When generation succeeds, normalize the raw trip JSON through TripModel.
      if (response.statusCode >= 200 &&
          response.statusCode < 300 &&
          decoded['success'] == true &&
          decoded['data'] is Map) {
        decoded['data'] = TripModel.fromJson(
          Map<String, dynamic>.from(decoded['data'] as Map),
        ).toJson();
        return decoded;
      }
      return {
        'success': false,
        'message':
            decoded['message']?.toString() ??
            'Trip generation failed (${response.statusCode}).',
        'statusCode': response.statusCode,
      };
    } on FormatException {
      return {
        'success': false,
        'message': 'The server returned malformed JSON.',
      };
    } on http.ClientException {
      return {
        'success': false,
        'message':
            'Unable to reach the trip service. Check your network and API URL.',
      };
    } on Exception catch (error) {
      // Show a friendly timeout message if the AI took longer than 180 seconds.
      final message = error.toString().contains('TimeoutException')
          ? 'Trip generation timed out. Please try again.'
          : 'Trip generation could not be completed.';
      return {'success': false, 'message': message};
    }
  }

  // Saves a generated trip itinerary to the user's account in MongoDB.
  static Future<Map<String, dynamic>> saveTrip(
    Map<String, dynamic> tripData,
    String token,
  ) async {
    // Post the itinerary payload to /trips and normalize the saved record with TripModel.
    final result = await post(endpoint: "/trips", body: tripData, token: token);
    if (result['success'] == true && result['data'] is Map) {
      result['data'] = TripModel.fromJson(
        Map<String, dynamic>.from(result['data'] as Map),
      ).toJson();
    }
    return result;
  }

  // Updates an existing saved trip itinerary by its database ID.
  static Future<Map<String, dynamic>> updateTrip(
    String tripId,
    Map<String, dynamic> tripData,
    String token,
  ) async {
    try {
      // Send a PUT request to /trips/:tripId with the edited itinerary fields.
      final response = await http
          .put(
            Uri.parse("${ApiConstants.baseUrl}/trips/$tripId"),
            headers: {
              "Content-Type": "application/json",
              "Authorization": "Bearer $token",
            },
            body: jsonEncode(tripData),
          )
          .timeout(const Duration(seconds: 30));
      final decoded = _decodeResponse(response);
      if (decoded['success'] == true && decoded['data'] is Map) {
        decoded['data'] = TripModel.fromJson(
          Map<String, dynamic>.from(decoded['data'] as Map),
        ).toJson();
      }
      return decoded;
    } catch (e) {
      return {"success": false, "message": "Update failed: $e"};
    }
  }

  // Deletes a saved trip from the backend database using its trip ID.
  static Future<Map<String, dynamic>> deleteTrip(
    String tripId,
    String token,
  ) async {
    try {
      // Send an authenticated DELETE request to /trips/:tripId.
      final response = await http
          .delete(
            Uri.parse("${ApiConstants.baseUrl}/trips/$tripId"),
            headers: {
              "Content-Type": "application/json",
              "Authorization": "Bearer $token",
            },
          )
          .timeout(const Duration(seconds: 30));
      return _decodeResponse(response);
    } catch (e) {
      return {"success": false, "message": "Delete failed: $e"};
    }
  }

  // Retrieves the full list of trips saved by the logged-in user.
  static Future<Map<String, dynamic>> getTrips(String token) async {
    return await get(endpoint: "/trips", token: token);
  }
}
