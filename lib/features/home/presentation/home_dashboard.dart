import 'dart:async';
import 'package:flutter/material.dart';
import 'package:smart_trip_ai/shared/widgets/app_background.dart';
import '../../../shared/components/app_drawer.dart';

class ChatMessage {
  final String text;
  final bool isUser;
  final DateTime timestamp;
  final Widget? customContent; // For rich itinerary cards

  ChatMessage({
    required this.text,
    required this.isUser,
    required this.timestamp,
    this.customContent,
  });
}

class HomeDashboard extends StatefulWidget {
  const HomeDashboard({super.key});

  @override
  State<HomeDashboard> createState() => _HomeDashboardState();
}

class _HomeDashboardState extends State<HomeDashboard> with TickerProviderStateMixin {
  final List<ChatMessage> _messages = [];
  final TextEditingController _inputController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  

  late AnimationController _typingController;
  
  bool _isTyping = false;

  @override
  void initState() {
    super.initState();
    


    // Typing animation controller
    _typingController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1200),
    )..repeat();
  }

  @override
  void dispose() {
    _typingController.dispose();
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

  void _sendMessage(String text) {
    if (text.trim().isEmpty) return;
    
    setState(() {
      _messages.add(ChatMessage(
        text: text,
        isUser: true,
        timestamp: DateTime.now(),
      ));
      _isTyping = true;
    });
    
    _inputController.clear();
    _scrollToBottom();

    // Simulate AI response delay
    Timer(const Duration(milliseconds: 1500), () {
      if (!mounted) return;
      
      Widget? richItinerary;
      String replyText = "";
      final lowercaseInput = text.toLowerCase();

      if (lowercaseInput.contains("bali")) {
        replyText = "Here is a personalized 3-day tropical itinerary for Bali under \$500:";
        richItinerary = _buildBaliItinerary();
      } else if (lowercaseInput.contains("mountain") || lowercaseInput.contains("trek")) {
        replyText = "Here is an optimized weekend trekking plan for you:";
        richItinerary = _buildTrekkingItinerary();
      } else if (lowercaseInput.contains("weekend") || lowercaseInput.contains("getaway")) {
        replyText = "Here is a quick weekend getaway travel suggestion:";
        richItinerary = _buildWeekendItinerary();
      } else {
        replyText = "I'd love to help you plan that trip! Please let me know your preferred destination, trip duration, group type (solo, family, couple), or budget range so I can generate a tailored itinerary.";
      }

      setState(() {
        _isTyping = false;
        _messages.add(ChatMessage(
          text: replyText,
          isUser: false,
          timestamp: DateTime.now(),
          customContent: richItinerary,
        ));
      });
      _scrollToBottom();
    });
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    
    return Scaffold(
      drawer: const AppDrawer(),
      body: SafeArea(
          child: Column(
            children: [
              // Premium Glassmorphic Top Navbar
              _buildAppBar(context),
              
              // Chat or Welcome Hub
              Expanded(
                child: _messages.isEmpty 
                    ? _buildWelcomeHub() 
                    : _buildConversationView(),
              ),

              // Typing Indicator
              if (_isTyping) _buildTypingIndicator(),

              // Bottom Chat Input panel
              _buildBottomInputBar(theme),
            ],
          ),
        ),
    );
  }

  // Header Component
  Widget _buildAppBar(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.4),
        border: Border(
          bottom: BorderSide(
            color: Colors.white.withValues(alpha: 0.3),
            width: 1,
          ),
        ),
      ),
      child: Row(
        children: [
          Builder(
            builder: (context) => Container(
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.6),
                borderRadius: BorderRadius.circular(12),
                boxShadow: const [
                  BoxShadow(
                    color: Colors.black12,
                    blurRadius: 6,
                    offset: Offset(0, 2),
                  )
                ],
              ),
              child: IconButton(
                onPressed: () => Scaffold.of(context).openDrawer(),
                icon: const Icon(
                  Icons.menu_rounded,
                  color: Colors.indigo,
                  size: 26,
                ),
              ),
            ),
          ),
          const Spacer(),
          // Premium Avatar Badge
          Container(
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: Colors.white, width: 2),
              boxShadow: const [
                BoxShadow(
                  color: Colors.black12,
                  blurRadius: 8,
                  offset: Offset(0, 3),
                )
              ],
            ),
            child: CircleAvatar(
              radius: 20,
              backgroundColor: Colors.indigo.shade50,
              child: const Text(
                "KB",
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  color: Colors.indigo,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  // Welcome Screen (Initial View)
  Widget _buildWelcomeHub() {
    return SingleChildScrollView(
      physics: const BouncingScrollPhysics(),
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 30),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          const SizedBox(height: 40),
          const Text(
            "Where to next, Kiran?",
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 26,
              fontWeight: FontWeight.w900,
              color: Colors.black87,
              letterSpacing: -0.5,
            ),
          ),
          const SizedBox(height: 12),
          const Text(
            "Tell me your budget, vibes, or dates. I'll craft a personalized itinerary for your next trip instantly.",
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 14,
              color: Colors.black54,
              height: 1.5,
            ),
          ),
          const SizedBox(height: 40),
          // Prompt Cards Section
          Align(
            alignment: Alignment.centerLeft,
            child: Text(
              "Try asking:",
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.bold,
                color: Colors.indigo.shade800,
              ),
            ),
          ),
          const SizedBox(height: 16),
          _buildPromptGrid(),
        ],
      ),
    );
  }

  // Grid list of pre-configured smart prompt cards
  Widget _buildPromptGrid() {
    final prompts = [
      {"icon": "🏖️", "title": "Bali Under \$500", "desc": "Plan a 3-day beach trip with cultural visits"},
      {"icon": "🏔️", "title": "Weekend Trekking", "desc": "Suggest nearby nature hikes and packaging essentials"},
      {"icon": "🍕", "title": "Rome Food Tour", "desc": "Optimize a 2-day historical culinary journey"},
      {"icon": "🎭", "title": "Cultural London", "desc": "Find museums and theatre shows for a solo weekend"},
    ];

    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 2,
        crossAxisSpacing: 12,
        mainAxisSpacing: 12,
        childAspectRatio: 1.25,
      ),
      itemCount: prompts.length,
      itemBuilder: (context, index) {
        final item = prompts[index];
        return Material(
          color: Colors.transparent,
          child: InkWell(
            onTap: () => _sendMessage("Plan my trip for ${item['title']!} - ${item['desc']!}"),
            borderRadius: BorderRadius.circular(16),
            child: Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.5),
                borderRadius: BorderRadius.circular(16),
                border: Border.all(
                  color: Colors.white.withValues(alpha: 0.5),
                  width: 1.5,
                ),
                boxShadow: const [
                  BoxShadow(
                    color: Colors.black12,
                    blurRadius: 10,
                    offset: Offset(0, 4),
                  )
                ],
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    item["icon"]!,
                    style: const TextStyle(fontSize: 22),
                  ),
                  const Spacer(),
                  Text(
                    item["title"]!,
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.bold,
                      color: Colors.black87,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    item["desc"]!,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 9.5,
                      color: Colors.black54,
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  // Conversation Screen (Scrolling chat messages)
  Widget _buildConversationView() {
    return ListView.builder(
      controller: _scrollController,
      physics: const BouncingScrollPhysics(),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
      itemCount: _messages.length,
      itemBuilder: (context, index) {
        final message = _messages[index];
        return _buildMessageRow(message);
      },
    );
  }

  Widget _buildMessageRow(ChatMessage message) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Row(
        mainAxisAlignment:
            message.isUser ? MainAxisAlignment.end : MainAxisAlignment.start,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (!message.isUser) ...[
            Container(
              margin: const EdgeInsets.only(right: 8, top: 4),
              child: CircleAvatar(
                radius: 16,
                backgroundColor: Colors.indigo,
                child: const Icon(
                  Icons.smart_toy_rounded,
                  size: 18,
                  color: Colors.white,
                ),
              ),
            ),
          ],
          Flexible(
            child: Column(
              crossAxisAlignment: message.isUser
                  ? CrossAxisAlignment.end
                  : CrossAxisAlignment.start,
              children: [
                // Speech Bubble
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: message.isUser
                        ? Colors.indigo.shade600
                        : Colors.white.withValues(alpha: 0.7),
                    borderRadius: BorderRadius.only(
                      topLeft: const Radius.circular(16),
                      topRight: const Radius.circular(16),
                      bottomLeft: Radius.circular(message.isUser ? 16 : 4),
                      bottomRight: Radius.circular(message.isUser ? 4 : 16),
                    ),
                    border: message.isUser
                        ? null
                        : Border.all(
                            color: Colors.white.withValues(alpha: 0.6),
                            width: 1,
                          ),
                    boxShadow: const [
                      BoxShadow(
                        color: Colors.black12,
                        blurRadius: 6,
                        offset: Offset(0, 3),
                      )
                    ],
                  ),
                  child: Text(
                    message.text,
                    style: TextStyle(
                      fontSize: 13.5,
                      color: message.isUser ? Colors.white : Colors.black87,
                      height: 1.4,
                    ),
                  ),
                ),
                // Custom Rich Content (Itineraries, Lists)
                if (message.customContent != null) ...[
                  const SizedBox(height: 8),
                  message.customContent!,
                ],
              ],
            ),
          ),
          if (message.isUser) ...[
            const SizedBox(width: 8),
            Container(
              margin: const EdgeInsets.only(top: 4),
              child: CircleAvatar(
                radius: 14,
                backgroundColor: Colors.indigo.shade100,
                child: const Icon(
                  Icons.person,
                  size: 16,
                  color: Colors.indigo,
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  // Typing animation
  Widget _buildTypingIndicator() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 10),
      alignment: Alignment.centerLeft,
      child: Row(
        children: [
          CircleAvatar(
            radius: 12,
            backgroundColor: Colors.indigo.shade100,
            child: const Icon(Icons.smart_toy_rounded, size: 14, color: Colors.indigo),
          ),
          const SizedBox(width: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.5),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              children: List.generate(3, (index) {
                return ScaleTransition(
                  scale: DelayTween(begin: 0.5, end: 1.0, delay: index * 0.2)
                      .animate(_typingController),
                  child: Container(
                    width: 6,
                    height: 6,
                    margin: const EdgeInsets.symmetric(horizontal: 2),
                    decoration: const BoxDecoration(
                      color: Colors.indigo,
                      shape: BoxShape.circle,
                    ),
                  ),
                );
              }),
            ),
          ),
        ],
      ),
    );
  }

  // Bottom Input Component
  Widget _buildBottomInputBar(ThemeData theme) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.4),
        border: Border(
          top: BorderSide(
            color: Colors.white.withValues(alpha: 0.3),
            width: 1,
          ),
        ),
      ),
      child: Row(
        children: [
          // Attachment Button
          IconButton(
            onPressed: () {
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Attachments coming soon')),
              );
            },
            icon: const Icon(
              Icons.add_circle_outline_rounded,
              color: Colors.indigo,
              size: 26,
            ),
          ),
          
          // Expanded input field
          Expanded(
            child: Container(
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.7),
                borderRadius: BorderRadius.circular(24),
                border: Border.all(
                  color: Colors.white.withValues(alpha: 0.6),
                  width: 1,
                ),
                boxShadow: const [
                  BoxShadow(
                    color: Colors.black12,
                    blurRadius: 6,
                    offset: Offset(0, 2),
                  )
                ],
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      child: TextField(
                        controller: _inputController,
                        maxLines: 3,
                        minLines: 1,
                        style: const TextStyle(fontSize: 13.5),
                        textInputAction: TextInputAction.send,
                        onSubmitted: (val) => _sendMessage(val),
                        decoration: const InputDecoration(
                          hintText: "Where to? e.g. Bali under \$500...",
                          border: InputBorder.none,
                          hintStyle: TextStyle(color: Colors.black38),
                        ),
                      ),
                    ),
                  ),
                  // Mic button
                  IconButton(
                    onPressed: () {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Voice commands coming soon')),
                      );
                    },
                    icon: const Icon(
                      Icons.mic_none_outlined,
                      color: Colors.black54,
                      size: 22,
                    ),
                  ),
                ],
              ),
            ),
          ),
          
          const SizedBox(width: 8),

          // Send Button
          Container(
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: LinearGradient(
                colors: [
                  Colors.indigo.shade600,
                  Colors.indigo.shade800,
                ],
              ),
              boxShadow: const [
                BoxShadow(
                  color: Colors.black12,
                  blurRadius: 6,
                  offset: Offset(0, 3),
                )
              ],
            ),
            child: IconButton(
              onPressed: () => _sendMessage(_inputController.text),
              icon: const Icon(
                Icons.send_rounded,
                color: Colors.white,
                size: 20,
              ),
            ),
          ),
        ],
      ),
    );
  }

  // Custom visual components for rich AI returns (Bali Itinerary Card)
  Widget _buildBaliItinerary() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.9),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.indigo.shade100, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Text("🏝️", style: TextStyle(fontSize: 22)),
              const SizedBox(width: 8),
              Text(
                "3-Day Bali Budget Escape",
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: Colors.indigo.shade800,
                ),
              ),
            ],
          ),
          const Divider(height: 20),
          _buildDaySchedule("Day 1: Ubud Culture & Sacred Forest", [
            "Morning: Sacred Monkey Forest Sanctuary (Entry ~\$5)",
            "Afternoon: Ubud Art Market & traditional Balinese lunch (~\$8)",
            "Evening: Campuhan Ridge Walk sunset stroll (Free)"
          ]),
          const SizedBox(height: 12),
          _buildDaySchedule("Day 2: Coastal Sunsets & Sea Temple", [
            "Morning: Travel to Seminyak, check in to budget guesthouse (~\$25/night)",
            "Afternoon: Relax at Seminyak Beach (Free)",
            "Evening: Watch sunset at Tanah Lot Temple (Entry ~\$4)"
          ]),
          const SizedBox(height: 12),
          _buildDaySchedule("Day 3: Scenic Island Adventure", [
            "All-Day: Fast boat to Nusa Penida island (Round-trip boat & tour ~\$35)",
            "Key spots: Kelingking Beach cliff and Angel's Billabong"
          ]),
          const Divider(height: 24),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                "Est. Lodging & Food:",
                style: TextStyle(fontSize: 12, color: Colors.grey.shade700),
              ),
              const Text(
                "\$130 - \$160",
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                "Est. Activities:",
                style: TextStyle(fontSize: 12, color: Colors.grey.shade700),
              ),
              const Text(
                "\$60 - \$80",
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                "Total Budget Projected:",
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: Colors.indigo.shade900),
              ),
              Text(
                "\$220 - \$240 (Excl. flights)",
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w900, color: Colors.teal.shade800),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // Trekking Itinerary Card
  Widget _buildTrekkingItinerary() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.9),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.teal.shade100, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Text("🏔️", style: TextStyle(fontSize: 22)),
              const SizedBox(width: 8),
              Text(
                "Weekend Mountain Ascent",
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: Colors.teal.shade800,
                ),
              ),
            ],
          ),
          const Divider(height: 20),
          _buildDaySchedule("Day 1: Hike to High Camp", [
            "08:00 AM: Reach base camp, start ascent through pine trails",
            "12:30 PM: Midpoint stream crossing & picnic lunch",
            "04:00 PM: Arrive at ridge camp, pitch tents, watch sunset"
          ]),
          const SizedBox(height: 12),
          _buildDaySchedule("Day 2: Summit Sunrise & Descent", [
            "04:30 AM: Headlamp-guided summit climb for sunrise",
            "07:00 AM: Breakfast at camp and pack down",
            "10:00 AM - 02:00 PM: Steady descent back to trailhead"
          ]),
          const Divider(height: 20),
          const Text(
            "🥾 Pack List Checklist:",
            style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 4),
          const Text(
            "• Hiking boots with good ankle support\n• 2L hydration pack/water bottles\n• Thermal layering & rain jacket\n• Headlamp with fresh batteries\n• Energy bars & pocket first-aid kit",
            style: TextStyle(fontSize: 11, height: 1.4, color: Colors.black54),
          ),
        ],
      ),
    );
  }

  // Weekend Getaway Itinerary Card
  Widget _buildWeekendItinerary() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.9),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.amber.shade200, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Text("🚗", style: TextStyle(fontSize: 22)),
              const SizedBox(width: 8),
              Text(
                "Urban & Nature Weekend Escape",
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: Colors.amber.shade900,
                ),
              ),
            ],
          ),
          const Divider(height: 20),
          _buildDaySchedule("Saturday: Local Culture & Diner tour", [
            "Morning: Stroll around historic district museums",
            "Afternoon: Taste-test local farmers' market crafts",
            "Evening: Boutique theatre show & rooftop coffee bar"
          ]),
          const SizedBox(height: 12),
          _buildDaySchedule("Sunday: Scenic Lake & Botanical Gardens", [
            "Morning: Drive to nearby lakeside park, rent kayaks",
            "Afternoon: Garden picnic & greenhouse tour",
            "Evening: Countryside dinner before driving back"
          ]),
        ],
      ),
    );
  }

  Widget _buildDaySchedule(String title, List<String> tasks) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            fontSize: 12.5,
            fontWeight: FontWeight.bold,
            color: Colors.black87,
          ),
        ),
        const SizedBox(height: 4),
        ...tasks.map((task) => Padding(
              padding: const EdgeInsets.only(left: 6, bottom: 2),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text("• ", style: TextStyle(fontSize: 12)),
                  Expanded(
                    child: Text(
                      task,
                      style: const TextStyle(
                        fontSize: 11.5,
                        color: Colors.black54,
                        height: 1.3,
                      ),
                    ),
                  ),
                ],
              ),
            )),
      ],
    );
  }
}

// Helper class to delay tween animation starts for typing indicators
class DelayTween extends Tween<double> {
  final double delay;

  DelayTween({super.begin, super.end, required this.delay});

  @override
  double lerp(double t) {
    final double adjustedT = (t - delay) / (1.0 - delay);
    return super.lerp(adjustedT.clamp(0.0, 1.0));
  }
}