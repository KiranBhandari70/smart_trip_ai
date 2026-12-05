// This model represents a single chat message bubble inside the AI travel assistant conversation.
// Each message tracks its text, whether the user or AI sent it, a timestamp, and optional trip itinerary JSON.

// Enum distinguishing messages sent by the AI travel assistant from messages typed by the user.
enum MessageSender { ai, user }

// Data model holding the text content, sender role, time sent, and optional generated itinerary map.
class MessageModel {
  // Fields storing the message text, who sent it, when it was sent, and any attached trip card data.
  final String text;
  final MessageSender sender;
  final DateTime timestamp;
  final Map<String, dynamic>? itinerary;

  // Constructor for creating a new chat message instance in memory.
  MessageModel({
    required this.text,
    required this.sender,
    required this.timestamp,
    this.itinerary,
  });

  // Factory constructor that converts a backend chat history JSON object into a MessageModel.
  factory MessageModel.fromJson(Map<String, dynamic> json) {
    return MessageModel(
      text: json['text'] ?? '',
      sender: json['sender'] == 'ai' ? MessageSender.ai : MessageSender.user,
      timestamp: json['timestamp'] != null
          ? DateTime.tryParse(json['timestamp'].toString()) ?? DateTime.now()
          : DateTime.now(),
      itinerary: json['itinerary'] is Map
          ? Map<String, dynamic>.from(json['itinerary'])
          : null,
    );
  }
}
