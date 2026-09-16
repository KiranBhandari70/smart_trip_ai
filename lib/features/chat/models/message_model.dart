enum MessageSender { ai, user }

class MessageModel {
  final String text;
  final MessageSender sender;
  final DateTime timestamp;

  MessageModel({
    required this.text,
    required this.sender,
    required this.timestamp,
  });

  factory MessageModel.fromJson(Map<String, dynamic> json) {
    return MessageModel(
      text: json['text'],
      sender: json['sender'] == 'ai' ? MessageSender.ai : MessageSender.user,
      timestamp: DateTime.parse(json['timestamp']),
    );
  }
}
