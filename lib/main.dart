// This is the main entry point of the Smart Trip AI Flutter application.
// It sets up global state providers for authentication, AI chat, and trip planning,
// handles the native splash screen, and routes the user to either Login or Home.

import 'package:flutter/material.dart';
import 'package:flutter_native_splash/flutter_native_splash.dart';
import 'package:provider/provider.dart';
import 'features/authentication/presentation/login_screen.dart';
import 'features/authentication/providers/auth_provider.dart';
import 'features/chat/providers/chat_provider.dart';
import 'features/itinerary/providers/trip_provider.dart';
import 'features/home/home_dashboard.dart';

// Starts the Flutter engine, keeps the splash screen visible, and launches the app with providers.
void main() async {
  // Ensure Flutter bindings are ready before calling native splash or async code.
  WidgetsBinding widgetsBinding = WidgetsFlutterBinding.ensureInitialized();
  // Keep the native splash screen on screen until our app finishes its startup delay.
  FlutterNativeSplash.preserve(widgetsBinding: widgetsBinding);
  
  // Register AuthProvider, ChatProvider, and TripProvider so any screen can access them.
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AuthProvider()),
        ChangeNotifierProvider(create: (_) => ChatProvider()),
        ChangeNotifierProvider(create: (_) => TripProvider()),
      ],
      child: const SmartTripAI(),
    ),
  );
}


// Root stateful widget that configures MaterialApp and decides the starting screen.
class SmartTripAI extends StatefulWidget {
  const SmartTripAI({super.key});

  @override
  State<SmartTripAI> createState() => _SmartTripAIState();
}

// State class for SmartTripAI that removes the splash screen and listens to login status.
class _SmartTripAIState extends State<SmartTripAI> {
  // Runs once when the root widget is first created to trigger splash screen removal.
  @override
  void initState() {
    super.initState();
    initialization();
  }

  // Waits for 3 seconds so the branding splash screen is visible, then removes it.
  void initialization() async {
    await Future.delayed(const Duration(seconds: 3));
    FlutterNativeSplash.remove();
  }

  // Builds the top-level MaterialApp and switches between HomeDashboard and LoginScreen.
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Smart Trip AI',
      // Watch AuthProvider so the app automatically opens HomeDashboard when a token exists.
      home: Consumer<AuthProvider>(
        builder: (context, auth, _) {
          if (auth.token != null) {
            return const HomeDashboard();
          }
          return const LoginScreen();
        },
      ),
    );
  }
}
