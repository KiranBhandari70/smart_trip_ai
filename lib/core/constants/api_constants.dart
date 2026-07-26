class ApiConstants {
  // Use YOUR_IP for physical device (e.g. '192.168.1.99')
  // Use 10.0.2.2 for Android Emulator
  static const String _ip = '192.168.1.22';
  
  static const String baseUrl = 'http://$_ip:5000/api';

  static const String login = '/auth/login';
  static const String register = '/auth/register';
  static const String me = '/auth/me';
  static const String generateTrip = '/trip/generate';
  static const String recommendations = '/trip/recommendations';
  static const String chat = '/chat';
  static const String chatHistory = '/chat/history';
  static const String resetChat = '/chat/reset';
}

