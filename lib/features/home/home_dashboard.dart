// This is the main Home Dashboard screen of Smart Trip AI after a user logs in.
// It features the AI chat assistant, quick-start destination prompts, trip form shortcut, and side drawer.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/constants/asset_paths.dart';
import '../../shared/components/app_drawer.dart';
import '../authentication/providers/auth_provider.dart';
import '../chat/models/message_model.dart';
import '../chat/providers/chat_provider.dart';
import '../itinerary/widgets/itinerary_card.dart';
import '../itinerary/presentation/generate_trip_screen.dart';
import '../profile/presentation/profile_screen.dart';
import '../profile/widgets/profile_header.dart';

// Stateful widget representing the primary conversational trip-planning hub.
class HomeDashboard extends StatefulWidget {
  const HomeDashboard({super.key});

  @override
  State<HomeDashboard> createState() => _HomeDashboardState();
}

// State class managing the message input box, auto-scrolling chat list, and active chat session loading.
class _HomeDashboardState extends State<HomeDashboard> {
  // Controllers for the bottom chat text field, conversation scroll view, and message count tracker.
  final TextEditingController _inputController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  int _lastObservedMessageCount = -1;

  // Loads the user's most recent active chat session as soon as the dashboard finishes its first frame.
  @override
  void initState() {
    super.initState();

    WidgetsBinding.instance.addPostFrameCallback((_) {
      final auth = Provider.of<AuthProvider>(context, listen: false);
      if (auth.token != null) {
        Provider.of<ChatProvider>(
          context,
          listen: false,
        ).fetchLatestActiveSession(auth.token!);
      }
    });
  }

  // Disposes the input and scroll controllers when leaving the dashboard.
  @override
  void dispose() {
    _inputController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  // Smoothly scrolls the chat ListView down to the newest message bubble.
  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  // Checks that the text and auth token are valid, sends the message to ChatProvider, and clears the input box.
  void _handleSendMessage(String text) {
    if (text.trim().isEmpty) return;

    final auth = Provider.of<AuthProvider>(context, listen: false);
    final chat = Provider.of<ChatProvider>(context, listen: false);

    // Warn the user if their login token is missing or expired.
    if (auth.token == null) {
      debugPrint("Token is NULL, cannot send message");
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Session expired. Please login again.")),
      );
      return;
    }

    debugPrint("Sending to provider: ${text.trim()}");
    chat.sendMessage(text.trim(), auth.token!);
    _inputController.clear();
    _scrollToBottom();
  }

  // Builds the dashboard layout with side drawer, top app bar, chat or welcome view, and bottom input bar.
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final chatProvider = Provider.of<ChatProvider>(context);
    final messages = chatProvider.messages;
    // Automatically scroll down whenever a new user or AI message is added.
    if (messages.length != _lastObservedMessageCount) {
      _lastObservedMessageCount = messages.length;
      _scrollToBottom();
    }

    return Scaffold(
      drawer: const AppDrawer(),
      body: SafeArea(
        child: Column(
          children: [
            // Custom top navigation bar with drawer menu button, trip form button, and profile avatar.
            _buildAppBar(context),

            // Main body showing either a loading spinner, the welcome prompt hub, or chat messages.
            Expanded(
              child: chatProvider.isLoading && messages.isEmpty
                  ? const Center(child: CircularProgressIndicator())
                  : messages.isEmpty
                  ? _buildWelcomeHub()
                  : _buildConversationView(messages),
            ),

            // Subtle indicator shown above the input bar while the AI is generating a reply.
            if (chatProvider.isLoading && messages.isNotEmpty)
              _buildTypingIndicator(),

            // Message input bar and send button pinned to the bottom of the screen.
            _buildBottomInputBar(theme, chatProvider.isLoading),
          ],
        ),
      ),
    );
  }

  // Builds the top bar with menu button, quick trip planner button, and user profile avatar.
  Widget _buildAppBar(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.4),
        border: const Border(
          bottom: BorderSide(color: Colors.white24, width: 1),
        ),
      ),
      child: Row(
        children: [
          // Button that opens the left-side AppDrawer navigation menu.
          Builder(
            builder: (context) => Container(
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.6),
                borderRadius: BorderRadius.circular(12),
              ),
              child: IconButton(
                onPressed: () => Scaffold.of(context).openDrawer(),
                icon: const Icon(Icons.menu_rounded, color: Colors.indigo),
              ),
            ),
          ),
          // Shortcut icon button to open the structured GenerateTripScreen form.
          IconButton(
            tooltip: 'Plan a trip',
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const GenerateTripScreen()),
            ),
            icon: const Icon(
              Icons.add_location_alt_outlined,
              color: Colors.indigo,
            ),
          ),
          const Spacer(),
          // Tappable user avatar that opens the ProfileScreen.
          GestureDetector(
            onTap: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const ProfileScreen()),
            ),
            child: ProfileHeader.buildUserAvatar(
              user: context.watch<AuthProvider>().user,
              size: 40,
            ),
          ),
        ],
      ),
    );
  }

  // Builds the empty-chat welcome view with a greeting, form planner button, and sample Nepal trip prompts.
  Widget _buildWelcomeHub() {
    return SingleChildScrollView(
      physics: const BouncingScrollPhysics(),
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 30),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          const SizedBox(height: 40),
          const Text(
            "Where to next?",
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 26, fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 12),
          const Text(
            "Tell me your budget, vibes, or dates. I'll craft a personalized itinerary instantly.",
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 14, color: Colors.black54),
          ),
          const SizedBox(height: 40),
          // Button that opens the guided form-based trip planner screen.
          FilledButton.icon(
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const GenerateTripScreen()),
            ),
            icon: const Icon(Icons.map_outlined),
            label: const Text('Plan with trip details'),
          ),
          const SizedBox(height: 18),
          // 2x2 grid of tappable example prompts to start chatting with one tap.
          _buildPromptGrid(),
        ],
      ),
    );
  }

  // Builds a 2-column grid of ready-made Nepal travel prompts (Pokhara, Chitwan, Kathmandu, Ilam).
  Widget _buildPromptGrid() {
    final prompts = [
      {
        "icon": "🏔️",
        "title": "3 days in Pokhara for 2 people, NPR 40000, nature and culture",
      },
      {
        "icon": "🌿",
        "title": "Plan Chitwan for 3 days with 2 travelers, wildlife, NPR 35000",
      },
      {
        "icon": "🛕",
        "title": "Kathmandu heritage trip, 2 people, 3 days, NPR 25000, culture",
      },
      {
        "icon": "🍵",
        "title": "Ilam tea country, 2 travelers, 3 days, NPR 30000, nature",
      },
    ];

    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 2,
        crossAxisSpacing: 12,
        mainAxisSpacing: 12,
        childAspectRatio: 1.2,
      ),
      itemCount: prompts.length,
      itemBuilder: (context, index) {
        final item = prompts[index];
        // Tapping any suggestion card immediately sends that prompt to the AI chat.
        return InkWell(
          onTap: () => _handleSendMessage(item['title']!),
          child: Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.5),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: Colors.white54),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Text(item["icon"]!, style: const TextStyle(fontSize: 20)),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    item["title"]!,
                    maxLines: 5,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  // Builds the scrollable list of user and AI chat bubbles.
  Widget _buildConversationView(List<MessageModel> messages) {
    return ListView.builder(
      controller: _scrollController,
      physics: const BouncingScrollPhysics(),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
      itemCount: messages.length,
      itemBuilder: (context, index) {
        return _buildMessageRow(messages[index], index == messages.length - 1);
      },
    );
  }

  // Builds a single chat row aligned right for user messages or left with an ItineraryCard/text bubble for AI.
  Widget _buildMessageRow(MessageModel message, bool isLast) {
    final isUser = message.sender == MessageSender.user;
    final chatProvider = Provider.of<ChatProvider>(context, listen: false);
    final itineraryToShow =
        message.itinerary ?? (isLast ? chatProvider.currentItinerary : null);
    final hasItineraryUi = !isUser && itineraryToShow != null;

    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Row(
        mainAxisAlignment: isUser
            ? MainAxisAlignment.end
            : MainAxisAlignment.start,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Show the circular Smart Trip AI logo avatar next to AI messages.
          if (!isUser)
            Container(
              width: 30,
              height: 30,
              padding: const EdgeInsets.all(3),
              decoration: BoxDecoration(
                color: Colors.white,
                shape: BoxShape.circle,
                boxShadow: [
                  BoxShadow(
                    color: Colors.indigo.withValues(alpha: 0.12),
                    blurRadius: 4,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: ClipOval(
                child: Image.asset(
                  AssetPaths.logo,
                  fit: BoxFit.contain,
                ),
              ),
            ),
          const SizedBox(width: 8),
          // Render the interactive ItineraryCard when the AI message includes a generated trip plan.
          if (hasItineraryUi)
            Expanded(
              child: ItineraryCard(data: itineraryToShow),
            )
          else
            // Otherwise render a standard rounded chat bubble for text messages.
            Flexible(
              child: Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: isUser
                      ? Colors.indigo
                      : Colors.white.withValues(alpha: 0.8),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Text(
                  message.text,
                  style: TextStyle(
                    color: isUser ? Colors.white : Colors.black87,
                  ),
                ),
              ),
            ),
          const SizedBox(width: 8),
          // Show the logged-in user's profile avatar on the right side of their own messages.
          if (isUser)
            ProfileHeader.buildUserAvatar(
              user: context.watch<AuthProvider>().user,
              size: 28,
            ),
        ],
      ),
    );
  }

  // Displays a small "AI is thinking..." label while waiting for the backend response.
  Widget _buildTypingIndicator() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 10),
      alignment: Alignment.centerLeft,
      child: const Text(
        "AI is thinking...",
        style: TextStyle(fontSize: 12, color: Colors.indigo),
      ),
    );
  }

  // Builds the bottom rounded message input field and send icon button.
  Widget _buildBottomInputBar(ThemeData theme, bool isLoading) {
    return Container(
      padding: const EdgeInsets.all(12),
      color: Colors.white.withValues(alpha: 0.4),
      child: Row(
        children: [
          // Text box where the traveler types their trip request or follow-up answer.
          Expanded(
            child: TextField(
              controller: _inputController,
              decoration: InputDecoration(
                hintText: "Where to?",
                filled: true,
                fillColor: Colors.white.withValues(alpha: 0.8),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(24),
                  borderSide: BorderSide.none,
                ),
              ),
              onSubmitted: isLoading ? null : _handleSendMessage,
            ),
          ),
          const SizedBox(width: 8),
          // Send button disabled while an AI response is still loading.
          IconButton(
            onPressed: isLoading
                ? null
                : () => _handleSendMessage(_inputController.text),
            icon: const Icon(Icons.send, color: Colors.indigo),
          ),
        ],
      ),
    );
  }
}
