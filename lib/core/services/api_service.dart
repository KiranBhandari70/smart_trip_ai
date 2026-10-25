import 'dart:convert';
import 'package:http/http.dart' as http;
import '../constants/api_constants.dart';
import '../../features/itinerary/models/trip_model.dart';

class ApiService {
  // Send OTP
  static Future<Map<String, dynamic>> sendOTP({
    required String name,
    required String email,
  }) async {
    try {
      final response = await http.post(
        Uri.parse("${ApiConstants.baseUrl}/auth/send-otp"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({"name": name, "email": email}),
      );
      return jsonDecode(response.body);
    } catch (e) {
      return {"success": false, "message": "Connection failed: $e"};
    }
  }

  // Verify OTP and Register
  static Future<Map<String, dynamic>> verifyAndRegister({
    required String name,
    required String email,
    required String password,
    required String otp,
  }) async {
    try {
      final response = await http.post(
        Uri.parse("${ApiConstants.baseUrl}/auth/verify-otp"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({
          "name": name,
          "email": email,
          "password": password,
          "otp": otp,
        }),
      );
      return jsonDecode(response.body);
    } catch (e) {
      return {"success": false, "message": "Connection failed: $e"};
    }
  }

  // Forgot Password
  static Future<Map<String, dynamic>> forgotPassword({
    required String email,
  }) async {
    try {
      final response = await http.post(
        Uri.parse("${ApiConstants.baseUrl}/auth/forgot-password"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({"email": email}),
      );
      return jsonDecode(response.body);
    } catch (e) {
      return {"success": false, "message": "Connection failed: $e"};
    }
  }

  // Reset Password
  static Future<Map<String, dynamic>> resetPassword({
    required String email,
    required String otp,
    required String password,
  }) async {
    try {
      final response = await http.post(
        Uri.parse("${ApiConstants.baseUrl}/auth/reset-password"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({"email": email, "otp": otp, "password": password}),
      );
      return jsonDecode(response.body);
    } catch (e) {
      return {"success": false, "message": "Connection failed: $e"};
    }
  }

  // Login
  static Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    try {
      final response = await http.post(
        Uri.parse("${ApiConstants.baseUrl}${ApiConstants.login}"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({"email": email, "password": password}),
      );

      return jsonDecode(response.body);
    } catch (e) {
      return {"success": false, "message": "Connection failed: $e"};
    }
  }

  // Google Login
  static Future<Map<String, dynamic>> googleLogin({
    required String name,
    required String email,
    required String googleId,
  }) async {
    try {
      final response = await http.post(
        Uri.parse("${ApiConstants.baseUrl}${ApiConstants.googleLogin}"),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({"name": name, "email": email, "googleId": googleId}),
      ).timeout(const Duration(seconds: 30));
      return jsonDecode(response.body);
    } catch (e) {
      return {"success": false, "message": "Connection failed: $e"};
    }
  }

  // Generic GET
  static Future<Map<String, dynamic>> get({
    required String endpoint,
    String? token,
  }) async {
    try {
      final response = await http
          .get(
            Uri.parse("${ApiConstants.baseUrl}$endpoint"),
            headers: {
              "Content-Type": "application/json",
              if (token != null) "Authorization": "Bearer $token",
            },
          )
          .timeout(const Duration(seconds: 120));

      return jsonDecode(response.body);
    } catch (e) {
      return {
        "success": false,
        "message": "Connection failed or timed out: $e",
      };
    }
  }

  // Generic POST
  static Future<Map<String, dynamic>> post({
    required String endpoint,
    required Map<String, dynamic> body,
    String? token,
  }) async {
    try {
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

      return jsonDecode(response.body);
    } catch (e) {
      return {
        "success": false,
        "message": "Connection failed or timed out: $e",
      };
    }
  }

  /// Generates and persists a trip through Express. The backend's generation
  /// route has a longer timeout because it calls the Python itinerary service.
  static Future<Map<String, dynamic>> generateTrip({
    required Map<String, dynamic> request,
    required String token,
  }) async {
    try {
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
      final message = error.toString().contains('TimeoutException')
          ? 'Trip generation timed out. Please try again.'
          : 'Trip generation could not be completed.';
      return {'success': false, 'message': message};
    }
  }

  // Trip APIs
  static Future<Map<String, dynamic>> saveTrip(
    Map<String, dynamic> tripData,
    String token,
  ) async {
    return await post(endpoint: "/trips", body: tripData, token: token);
  }

  static Future<Map<String, dynamic>> updateTrip(
    String tripId,
    Map<String, dynamic> tripData,
    String token,
  ) async {
    try {
      final response = await http.put(
        Uri.parse("${ApiConstants.baseUrl}/trips/$tripId"),
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer $token",
        },
        body: jsonEncode(tripData),
      );
      return jsonDecode(response.body);
    } catch (e) {
      return {"success": false, "message": "Update failed: $e"};
    }
  }

  static Future<Map<String, dynamic>> getTrips(String token) async {
    return await get(endpoint: "/trips", token: token);
  }
}
