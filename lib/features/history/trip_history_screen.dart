// Chat History screen for the Smart Trip AI Flutter app.
// Displays a list of all past AI trip planning conversations for the logged-in user
// and lets them tap any past session to reopen it in the chat screen.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../authentication/providers/auth_provider.dart';
import '../chat/providers/chat_provider.dart';

// Main stateful widget that shows the user's saved chat history sessions.
class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

// State class that loads past chat sessions when the screen opens and builds the history list UI.
class _HistoryScreenState extends State<HistoryScreen> {
  // Fetch all previous chat sessions from the backend right after the first frame renders.
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadSessions();
    });
  }

  // Reads the user's login token and asks ChatProvider to load all saved chat sessions.
  Future<void> _loadSessions() async {
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final chat = Provider.of<ChatProvider>(context, listen: false);
    if (auth.token != null) {
      await chat.fetchAllSessions(auth.token!);
    }
  }

  // Builds the Chat History screen with a loading spinner, empty message, or pull-to-refresh list.
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Chat History"),
        centerTitle: true,
      ),
      body: Consumer<ChatProvider>(
        builder: (context, chatProvider, child) {
          // Show a centered loading spinner while sessions are being fetched for the first time.
          if (chatProvider.isLoading && chatProvider.chatSessions.isEmpty) {
            return const Center(child: CircularProgressIndicator());
          }

          // Show a friendly empty-state icon and message when the user has no past chats yet.
          if (chatProvider.chatSessions.isEmpty) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.chat_bubble_outline, size: 64, color: Colors.grey.shade400),
                  const SizedBox(height: 16),
                  const Text("No past chats found. Start planning a trip!"),
                ],
              ),
            );
          }

          // Render a pull-to-refresh list of cards, one for each saved chat session.
          return RefreshIndicator(
            onRefresh: _loadSessions,
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: chatProvider.chatSessions.length,
              itemBuilder: (context, index) {
                final session = chatProvider.chatSessions[index];
                // Each card displays the chat title, start date, and opens that conversation on tap.
                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: ListTile(
                    leading: const CircleAvatar(
                      child: Icon(Icons.history_edu_rounded, size: 20),
                    ),
                    title: Text(
                      session['title'] ?? "New Chat",
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    subtitle: Text(
                      "Started: ${session['createdAt'].toString().split('T')[0]}",
                      style: const TextStyle(fontSize: 12),
                    ),
                    trailing: const Icon(Icons.arrow_forward_ios, size: 16),
                    // Load the selected chat messages into ChatProvider and return to the chat screen.
                    onTap: () async {
                      final navigator = Navigator.of(context);
                      final auth = Provider.of<AuthProvider>(context, listen: false);
                      if (auth.token != null) {
                        await chatProvider.loadSpecificSession(session['_id'], auth.token!);
                        if (mounted) {
                          navigator.pop();
                        }
                      }
                    },
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }
}
