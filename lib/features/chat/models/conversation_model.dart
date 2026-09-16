class ConversationResponse {
  final bool success;
  final String type;
  final String? message;
  final dynamic itinerary;

  ConversationResponse({
    required this.success,
    required this.type,
    this.message,
    this.itinerary,
  });

  factory ConversationResponse.fromJson(
      Map<String, dynamic> json) {
    return ConversationResponse(
      success: json["success"],
      type: json["type"] ?? "chat",
      message: json["message"],
      itinerary: json["itinerary"],
    );
  }
}