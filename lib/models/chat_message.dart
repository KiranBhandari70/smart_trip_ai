enum MessageSender { ai, user }

class ChatMessage {
  final String text;
  final MessageSender sender;
  final DateTime timestamp;

  ChatMessage({
    required this.text,
    required this.sender,
    required this.timestamp,
  });

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    return ChatMessage(
      text: json['text'],
      sender: json['sender'] == 'ai' ? MessageSender.ai : MessageSender.user,
      timestamp: DateTime.parse(json['timestamp']),
    );
  }
}
