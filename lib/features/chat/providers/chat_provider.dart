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
    debugPrint("Sending message: $text");

    // 1. Add user message locally
    _messages.add(MessageModel(
      text: text,
      sender: MessageSender.user,
      timestamp: DateTime.now(),
    ));
    _isLoading = true;
    notifyListeners();

    try {
      final url = Uri.parse("${ApiConstants.baseUrl}${ApiConstants.chat}");
      debugPrint("API URL: $url");

      final response = await http.post(
        url,
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer $token"
        },
        body: jsonEncode({"message": text}),
      ).timeout(const Duration(seconds: 120));

      debugPrint("Response Status: ${response.statusCode}");
      debugPrint("Response Body: ${response.body}");

      final data = jsonDecode(response.body);

      if (data['success']) {
        if (data['type'] == 'chat') {
          _messages.add(MessageModel(
            text: data['message'],
            sender: MessageSender.ai,
            timestamp: DateTime.now(),
          ));
        } else if (data['type'] == 'itinerary') {
          _currentItinerary = data['data'];
          _messages.add(MessageModel(
            text: "I've ready your itinerary! ✨",
            sender: MessageSender.ai,
            timestamp: DateTime.now(),
          ));
        }
      } else {
        throw Exception(data['message'] ?? "Unknown error");
      }
    } catch (e) {
      debugPrint("Chat Error: $e");
      _messages.add(MessageModel(
        text: "Sorry, I'm having trouble connecting to the server ($e). Please check your connection.",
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
      ).timeout(const Duration(seconds: 10));

      final data = jsonDecode(response.body);
      if (data['success']) {
        _messages.clear();
        if (data['messages'] != null) {
          for (var m in data['messages']) {
            _messages.add(MessageModel.fromJson(m));
          }
        }

        // If there's a last itinerary in history, load it
        if (data['preferences'] != null && data['status'] == 'completed') {
          // We could handle showing the completed itinerary here if needed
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
      );
      final data = jsonDecode(response.body);
      if (data['success']) {
        _messages.clear();
        _currentItinerary = null;
        for (var m in data['messages']) {
          _messages.add(MessageModel.fromJson(m));
        }
      }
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

