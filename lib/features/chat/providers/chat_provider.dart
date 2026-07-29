import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import '../../../core/constants/api_constants.dart';
import '../models/message_model.dart';

class ChatProvider extends ChangeNotifier {
  final List<MessageModel> _messages = [];
  bool _isLoading = false;
  Map<String, dynamic>? _currentItinerary;

  List<MessageModel> get messages => _messages;
  bool get isLoading => _isLoading;
  Map<String, dynamic>? get currentItinerary => _currentItinerary;

  Future<void> sendMessage(String text, String token) async {
    debugPrint("ChatProvider: Sending message: $text");

    _messages.add(MessageModel(
      text: text,
      sender: MessageSender.user,
      timestamp: DateTime.now(),
    ));
    _isLoading = true;
    notifyListeners();

    try {
      final url = Uri.parse("${ApiConstants.baseUrl}${ApiConstants.chat}");
      
      final response = await http.post(
        url,
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer $token"
        },
        body: jsonEncode({"message": text}),
      ).timeout(const Duration(seconds: 120));

      if (response.body.isEmpty) {
        throw Exception("Server returned an empty body");
      }

      final dynamic data = jsonDecode(response.body);

      if (data is Map && data['success'] == true) {
        if (data['type'] == 'chat') {
          _messages.add(MessageModel(
            text: data['message']?.toString() ?? "AI didn't provide a response",
            sender: MessageSender.ai,
            timestamp: DateTime.now(),
          ));
        } else if (data['type'] == 'itinerary') {
          _currentItinerary = data['data'];
          _messages.add(MessageModel(
            text: "I've generated your perfect itinerary! ✨",
            sender: MessageSender.ai,
            timestamp: DateTime.now(),
          ));
        }
      } else {
        String errorMsg = "API Error";
        if (data is Map && data['message'] != null) {
          errorMsg = data['message'].toString();
        }
        _messages.add(MessageModel(
          text: "AI Error: $errorMsg",
          sender: MessageSender.ai,
          timestamp: DateTime.now(),
        ));
      }

    } catch (e) {
      debugPrint("ChatProvider Error: $e");
      _messages.add(MessageModel(
        text: "Connection Issue: $e",
        sender: MessageSender.ai,
        timestamp: DateTime.now(),
      ));
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadHistory(String token) async {
    _isLoading = true;
    notifyListeners();

    try {
      final response = await http.get(
        Uri.parse("${ApiConstants.baseUrl}${ApiConstants.chatHistory}"),
        headers: {"Authorization": "Bearer $token"},
      ).timeout(const Duration(seconds: 15));

      final dynamic data = jsonDecode(response.body);
      if (data is Map && data['success'] == true) {
        _messages.clear();
        if (data['messages'] is List) {
          for (var m in data['messages']) {
            _messages.add(MessageModel.fromJson(m));
          }
        }

        if (data['itinerary'] != null) {
          _currentItinerary = data['itinerary'];
        } else {
          _currentItinerary = null;
        }
      }
    } catch (e) {
      debugPrint("Load History Error: $e");
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> resetChat(String token) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await http.post(
        Uri.parse("${ApiConstants.baseUrl}${ApiConstants.resetChat}"),
        headers: {"Authorization": "Bearer $token"},
      ).timeout(const Duration(seconds: 10));

      final dynamic data = jsonDecode(response.body);
      if (data is Map && data['success'] == true) {
        _messages.clear();
        _currentItinerary = null;
        if (data['messages'] is List) {
          for (var m in data['messages']) {
            _messages.add(MessageModel.fromJson(m));
          }
        }
      }
    } catch (e) {
      debugPrint("Reset Chat Error: $e");
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void newChat() {
    _messages.clear();
    _currentItinerary = null;
    notifyListeners();
  }
}
