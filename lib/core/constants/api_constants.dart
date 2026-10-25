class ApiConstants {
  // Physical-device fallback for the current Wi-Fi network. Emulators should
  // override this with http://10.0.2.2:5000/api.
  // Accept either the server origin or its /api root from --dart-define.
  static final String baseUrl = _normalizeBaseUrl(
    const String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://192.168.1.50:5000/api',
    ).trim(),
  );

  static String _normalizeBaseUrl(String value) {
    final uri = Uri.parse(value);
    final path = uri.path.replaceFirst(RegExp(r'/+$'), '');
    final apiPath = path.toLowerCase().endsWith('/api') ? path : '$path/api';
    return uri.replace(path: apiPath).toString().replaceFirst(RegExp(r'/+$'), '');
  }

  static const String login = '/auth/login';
  static const String googleLogin = '/auth/google-login';
  static const String register = '/auth/register';
  static const String me = '/auth/me';
  static const String generateTrip = '/trips/generate';
  static const String recommendations = '/trip/recommendations';
  static const String chat = '/chat';
  static const String chatHistory = '/chat/history';
  static const String resetChat = '/chat/reset';
}
