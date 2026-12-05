// This file stores the backend server base URL and API endpoint paths used across the app.
// Keeping all URLs in one constant class makes it easy to switch between local and live servers.

// Holds static URL strings and helper logic for building clean API endpoint addresses.
class ApiConstants {
  // Reads API_BASE_URL from build arguments or falls back to the local Wi-Fi server IP.
  static final String baseUrl = _normalizeBaseUrl(
    const String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'https://smart-trip-ai-t07z.onrender.com/api',
    ).trim(),
  );

  // Cleans up trailing slashes and makes sure the base URL always ends with /api.
  static String _normalizeBaseUrl(String value) {
    final uri = Uri.parse(value);
    final path = uri.path.replaceFirst(RegExp(r'/+$'), '');
    final apiPath = path.toLowerCase().endsWith('/api') ? path : '$path/api';
    return uri.replace(path: apiPath).toString().replaceFirst(RegExp(r'/+$'), '');
  }

  // Endpoint paths for user authentication, trip itinerary generation, and AI chat.
  static const String login = '/auth/login';
  static const String googleLogin = '/auth/google-login';
  static const String me = '/auth/me';
  static const String generateTrip = '/trips/generate';
  static const String chat = '/chat';
  static const String resetChat = '/chat/reset';
}
