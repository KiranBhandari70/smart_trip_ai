import 'package:flutter/material.dart';
import 'package:flutter_native_splash/flutter_native_splash.dart';
import 'package:provider/provider.dart';
import 'features/authentication/presentation/login_screen.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'features/authentication/providers/auth_provider.dart';
import 'features/chat/providers/chat_provider.dart';
import 'features/itinerary/providers/trip_provider.dart';
import 'features/home/presentation/home_dashboard.dart';

void main() async {
  WidgetsBinding widgetsBinding = WidgetsFlutterBinding.ensureInitialized();
  FlutterNativeSplash.preserve(widgetsBinding: widgetsBinding);
  
  try {
    await dotenv.load(fileName: ".env");
  } catch (e) {
    debugPrint("Warning: .env file not found or could not be loaded");
  }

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


class SmartTripAI extends StatefulWidget {
  const SmartTripAI({super.key});

  @override
  State<SmartTripAI> createState() => _SmartTripAIState();
}

class _SmartTripAIState extends State<SmartTripAI> {
  @override
  void initState() {
    super.initState();
    initialization();
  }

  void initialization() async {
    await Future.delayed(const Duration(seconds: 3));
    FlutterNativeSplash.remove();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Smart Trip AI',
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
