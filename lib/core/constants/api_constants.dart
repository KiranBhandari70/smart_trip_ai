class ApiConstants {
  // Override with --dart-define=API_BASE_URL=... for the selected run target.
  // Android Emulator reaches the host machine through 10.0.2.2.
  static final String baseUrl = const String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://192.168.1.17:5000/api',
  ).replaceFirst(RegExp(r'/$'), '');

  static const String login = '/auth/login';
  static const String register = '/auth/register';
  static const String me = '/auth/me';
  static const String generateTrip = '/trips/generate';
  static const String recommendations = '/trip/recommendations';
  static const String chat = '/chat';
  static const String chatHistory = '/chat/history';
  static const String resetChat = '/chat/reset';
}
