import 'package:smart_trip_ai/core/constants/api_constants.dart';
import 'package:smart_trip_ai/core/services/api_service.dart';
import 'package:smart_trip_ai/core/services/storage_service.dart';

class ChatService {

  Future<Map<String, dynamic>> sendMessage(
      String message,
      ) async {

    final token = await StorageService.getToken();

    return await ApiService.post(
      endpoint: ApiConstants.chat,
      token: token,
      body: {
        "message": message,
      },
    );
  }

  Future<Map<String, dynamic>> getHistory() async {

    final token = await StorageService.getToken();

    return await ApiService.get(
      endpoint: ApiConstants.chatHistory,
      token: token,
    );
  }

  Future<Map<String, dynamic>> resetChat() async {

    final token = await StorageService.getToken();

    return await ApiService.post(
      endpoint: ApiConstants.resetChat,
      token: token,
      body: {},
    );
  }

}