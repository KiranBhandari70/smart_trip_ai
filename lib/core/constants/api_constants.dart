class ApiConstants {
  // Replace YOUR_IP with the IPv4 address from ipconfig (e.g., 192.168.1.15)
  static const String baseUrl = 'http://192.168.1.99:5000/api';

  static const String login = '/auth/login';
  static const String register = '/auth/register';
  static const String me = '/auth/me';
  static const String generateTrip = '/trip/generate';
  static const String recommendations = '/trip/recommendations';
}
