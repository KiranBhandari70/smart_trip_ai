import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../authentication/providers/auth_provider.dart';
import '../chat/providers/chat_provider.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadSessions();
    });
  }

  Future<void> _loadSessions() async {
    final auth = Provider.of<AuthProvider>(context, listen: false);
    final chat = Provider.of<ChatProvider>(context, listen: false);
    if (auth.token != null) {
      await chat.fetchAllSessions(auth.token!);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Chat History"),
        centerTitle: true,
      ),
      body: Consumer<ChatProvider>(
        builder: (context, chatProvider, child) {
          if (chatProvider.isLoading && chatProvider.chatSessions.isEmpty) {
            return const Center(child: CircularProgressIndicator());
          }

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

          return RefreshIndicator(
            onRefresh: _loadSessions,
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: chatProvider.chatSessions.length,
              itemBuilder: (context, index) {
                final session = chatProvider.chatSessions[index];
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
                    onTap: () async {
                      final auth = Provider.of<AuthProvider>(context, listen: false);
                      if (auth.token != null) {
                        await chatProvider.loadSpecificSession(session['_id'], auth.token!);
                        if (mounted) {
                          Navigator.pop(context); // Go back to Home/Chat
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
