import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import '../../../core/constants/api_constants.dart';
import '../../itinerary/models/trip_model.dart';
import '../models/message_model.dart';

class ChatProvider extends ChangeNotifier {
  final List<MessageModel> _messages = [];
  bool _isLoading = false;
  Map<String, dynamic>? _currentItinerary;
  String? _activeConversationId;
  List<dynamic> _chatSessions = [];

  List<MessageModel> get messages => _messages;
  bool get isLoading => _isLoading;
  Map<String, dynamic>? get currentItinerary => _currentItinerary;
  List<dynamic> get chatSessions => _chatSessions;
  String? get activeConversationId => _activeConversationId;

  Future<void> sendMessage(String text, String token) async {
    _messages.add(
      MessageModel(
        text: text,
        sender: MessageSender.user,
        timestamp: DateTime.now(),
      ),
    );
    _isLoading = true;
    notifyListeners();

    try {
      final url = Uri.parse("${ApiConstants.baseUrl}${ApiConstants.chat}");

      final response = await http
          .post(
            url,
            headers: {
              "Content-Type": "application/json",
              "Authorization": "Bearer $token",
            },
            body: jsonEncode({
              "message": text,
              "conversationId": _activeConversationId,
            }),
          )
          .timeout(const Duration(seconds: 120));

      final dynamic data = jsonDecode(response.body);
      debugPrint(
        'Chat API response: status=${response.statusCode}, '
        'type=${data is Map ? data['type'] : data.runtimeType}, '
        'keys=${data is Map ? data.keys.toList() : 'non-object JSON'}',
      );

      if (data is Map && data['conversationId'] != null) {
        _activeConversationId = data['conversationId'].toString();
      }

      if (response.statusCode < 200 ||
          response.statusCode >= 300 ||
          data is! Map ||
          data['success'] != true) {
        final message = data is Map && data['message'] != null
            ? data['message'].toString()
            : 'The trip assistant could not complete that request.';
        throw Exception(message);
      }

      if (data['type'] == 'chat') {
        _currentItinerary = null;
        _messages.add(
          MessageModel(
            text: data['message']?.toString() ?? "AI didn't provide a response",
            sender: MessageSender.ai,
            timestamp: DateTime.now(),
          ),
        );
      } else if (data['type'] == 'itinerary') {
        final itinerary = data['data'];
        _currentItinerary = itinerary is Map
            ? TripModel.fromJson(Map<String, dynamic>.from(itinerary)).data
            : null;
        _messages.add(
          MessageModel(
            text: data['assistantMessage']?.toString().trim().isNotEmpty == true
                ? data['assistantMessage'].toString()
                : "I’ve created your itinerary from the trained destination recommendations. ✨",
            sender: MessageSender.ai,
            timestamp: DateTime.now(),
            itinerary: _currentItinerary,
          ),
        );
      } else {
        // Never silently drop a successful response if the backend adds or
        // changes its response type. Surface its readable text in the chat.
        _currentItinerary = null;
        final reply = data['message'] ?? data['assistantMessage'] ??
            'The assistant returned a response I could not display.';
        _messages.add(
          MessageModel(
            text: reply.toString(),
            sender: MessageSender.ai,
            timestamp: DateTime.now(),
          ),
        );
      }
    } catch (e) {
      debugPrint('Chat API request failed: $e');
      _currentItinerary = null;
      final message = e.toString().replaceFirst('Exception: ', '');
      _messages.add(
        MessageModel(
          text:
              message.contains('SocketException') ||
                  message.contains('TimeoutException')
              ? 'Could not reach the trip assistant. Check your connection and try again.'
              : message,
          sender: MessageSender.ai,
          timestamp: DateTime.now(),
        ),
      );
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> fetchAllSessions(String token) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await http
          .get(
            Uri.parse("${ApiConstants.baseUrl}/chat/sessions"),
            headers: {"Authorization": "Bearer $token"},
          )
          .timeout(const Duration(seconds: 30));
      final data = jsonDecode(response.body);
      if (data['success'] == true) {
        _chatSessions = data['data'];
      }
    } catch (e) {
      debugPrint("Fetch Sessions Error: $e");
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadSpecificSession(String sessionId, String token) async {
    _isLoading = true;
    _messages.clear();
    _currentItinerary = null;
    _activeConversationId = sessionId;
    notifyListeners();

    try {
      final response = await http
          .get(
            Uri.parse("${ApiConstants.baseUrl}/chat/history/$sessionId"),
            headers: {"Authorization": "Bearer $token"},
          )
          .timeout(const Duration(seconds: 30));

      final data = jsonDecode(response.body);
      if (data['success'] == true) {
        if (data['messages'] is List) {
          for (var m in data['messages']) {
            _messages.add(MessageModel.fromJson(m));
          }
        }
        final itinerary = data['itinerary'];
        _currentItinerary = itinerary is Map
            ? TripModel.fromJson(Map<String, dynamic>.from(itinerary)).data
            : null;
        if (_currentItinerary != null && _messages.isNotEmpty) {
          for (int i = _messages.length - 1; i >= 0; i--) {
            if (_messages[i].sender == MessageSender.ai) {
              _messages[i] = MessageModel(
                text: _messages[i].text,
                sender: _messages[i].sender,
                timestamp: _messages[i].timestamp,
                itinerary: _currentItinerary,
              );
              break;
            }
          }
        }
      }
    } catch (e) {
      debugPrint("Load Specific Session Error: $e");
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> resetChat(String token) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await http
          .post(
            Uri.parse("${ApiConstants.baseUrl}/chat/reset"),
            headers: {"Authorization": "Bearer $token"},
          )
          .timeout(const Duration(seconds: 30));

      final data = jsonDecode(response.body);
      if (data['success'] == true) {
        _messages.clear();
        _currentItinerary = null;
        _activeConversationId = data['conversationId']?.toString();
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

  Future<void> fetchLatestActiveSession(String token) async {
    _isLoading = true;
    notifyListeners();
    try {
      final response = await http
          .get(
            Uri.parse("${ApiConstants.baseUrl}/chat/sessions"),
            headers: {"Authorization": "Bearer $token"},
          )
          .timeout(const Duration(seconds: 30));
      final data = jsonDecode(response.body);
      if (data['success'] == true &&
          data['data'] != null &&
          (data['data'] as List).isNotEmpty) {
        final sessions = data['data'] as List;
        // Try to find the latest collecting session, otherwise just the latest one
        final active = sessions.firstWhere(
          (s) => s['status'] == 'collecting',
          orElse: () => sessions[0],
        );
        await loadSpecificSession(active['_id'], token);
      } else {
        // If no sessions exist, reset/start a new one
        await resetChat(token);
      }
    } catch (e) {
      debugPrint("Fetch Latest Active Session Error: $e");
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void updateItinerary(Map<String, dynamic> updated) {
    final normalized = TripModel.fromJson(updated).data;
    final updatedId = normalized['_id']?.toString();
    if (_currentItinerary != null &&
        (_currentItinerary!['_id']?.toString() == updatedId ||
            updatedId == null)) {
      _currentItinerary = normalized;
    }
    for (int i = 0; i < _messages.length; i++) {
      final msgItinerary = _messages[i].itinerary;
      if (msgItinerary != null &&
          (msgItinerary['_id']?.toString() == updatedId || updatedId == null)) {
        _messages[i] = MessageModel(
          text: _messages[i].text,
          sender: _messages[i].sender,
          timestamp: _messages[i].timestamp,
          itinerary: normalized,
        );
      }
    }
    notifyListeners();
  }
}
