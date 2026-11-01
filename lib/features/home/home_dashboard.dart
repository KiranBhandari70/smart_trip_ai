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

class HomeDashboard extends StatefulWidget {
  const HomeDashboard({super.key});

  @override
  State<HomeDashboard> createState() => _HomeDashboardState();
}

class _HomeDashboardState extends State<HomeDashboard> {
  final TextEditingController _inputController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  int _lastObservedMessageCount = -1;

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

  @override
  void dispose() {
    _inputController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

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

  void _handleSendMessage(String text) {
    if (text.trim().isEmpty) return;

    final auth = Provider.of<AuthProvider>(context, listen: false);
    final chat = Provider.of<ChatProvider>(context, listen: false);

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

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final chatProvider = Provider.of<ChatProvider>(context);
    final messages = chatProvider.messages;
    if (messages.length != _lastObservedMessageCount) {
      _lastObservedMessageCount = messages.length;
      _scrollToBottom();
    }

    return Scaffold(
      drawer: const AppDrawer(),
      body: SafeArea(
        child: Column(
          children: [
            _buildAppBar(context),

            Expanded(
              child: chatProvider.isLoading && messages.isEmpty
                  ? const Center(child: CircularProgressIndicator())
                  : messages.isEmpty
                  ? _buildWelcomeHub()
                  : _buildConversationView(messages),
            ),

            if (chatProvider.isLoading && messages.isNotEmpty)
              _buildTypingIndicator(),

            _buildBottomInputBar(theme, chatProvider.isLoading),
          ],
        ),
      ),
    );
  }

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
          FilledButton.icon(
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const GenerateTripScreen()),
            ),
            icon: const Icon(Icons.map_outlined),
            label: const Text('Plan with trip details'),
          ),
          const SizedBox(height: 18),
          _buildPromptGrid(),
        ],
      ),
    );
  }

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

  Widget _buildMessageRow(MessageModel message, bool isLast) {
    final isUser = message.sender == MessageSender.user;
    final chatProvider = Provider.of<ChatProvider>(context, listen: false);
    final itineraryToShow =
        message.itinerary ?? (isLast ? chatProvider.currentItinerary : null);

    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: isUser
            ? CrossAxisAlignment.end
            : CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: isUser
                ? MainAxisAlignment.end
                : MainAxisAlignment.start,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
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
              if (isUser)
                ProfileHeader.buildUserAvatar(
                  user: context.watch<AuthProvider>().user,
                  size: 28,
                ),
            ],
          ),
          if (!isUser && itineraryToShow != null)
            Padding(
              padding: const EdgeInsets.only(top: 12, left: 36),
              child: ItineraryCard(data: itineraryToShow),
            ),
        ],
      ),
    );
  }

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

  Widget _buildBottomInputBar(ThemeData theme, bool isLoading) {
    return Container(
      padding: const EdgeInsets.all(12),
      color: Colors.white.withValues(alpha: 0.4),
      child: Row(
        children: [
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
