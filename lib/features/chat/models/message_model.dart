enum MessageSender { ai, user }

class MessageModel {
  final String text;
  final MessageSender sender;
  final DateTime timestamp;
  final Map<String, dynamic>? itinerary;

  MessageModel({
    required this.text,
    required this.sender,
    required this.timestamp,
    this.itinerary,
  });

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
