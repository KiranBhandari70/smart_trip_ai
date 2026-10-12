import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:smart_trip_ai/features/authentication/providers/auth_provider.dart';
import 'package:smart_trip_ai/features/itinerary/presentation/generate_trip_screen.dart';
import 'package:smart_trip_ai/features/itinerary/providers/trip_provider.dart';

void main() {
  testWidgets('trip generation form exposes the required trip preferences', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider(create: (_) => AuthProvider()),
          ChangeNotifierProvider(create: (_) => TripProvider()),
        ],
        child: const MaterialApp(home: GenerateTripScreen()),
      ),
    );

    expect(find.text('Origin'), findsOneWidget);
    expect(find.text('Destination'), findsOneWidget);
    expect(find.text('Days'), findsOneWidget);
    expect(find.text('Travelers'), findsOneWidget);
    expect(find.text('Total budget (NPR)'), findsOneWidget);
    expect(find.text('Interests (comma separated)'), findsOneWidget);
    expect(find.text('Season'), findsOneWidget);
  });
}
