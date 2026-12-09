import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:smart_trip_ai/core/utils/validators.dart';
import 'package:smart_trip_ai/features/authentication/presentation/register_otp_screen.dart';
import 'package:smart_trip_ai/features/authentication/providers/auth_provider.dart';
import 'package:smart_trip_ai/features/chat/models/message_model.dart';
import 'package:smart_trip_ai/features/chat/providers/chat_provider.dart';
import 'package:smart_trip_ai/features/itinerary/providers/trip_provider.dart';

void main() {
  group('Validators', () {
    test('validateEmail trims autofill spaces and accepts plus tags and modern TLDs', () {
      expect(Validators.validateEmail('kiran@gmail.com '), isNull);
      expect(Validators.validateEmail('kiran+uat@smarttrip.travel'), isNull);
      expect(Validators.validateEmail('invalid-email'), isNotNull);
      expect(Validators.validateEmail('   '), 'Email is required');
    });

    test('validateName enforces minimum 3-character backend rule', () {
      expect(Validators.validateName('Al'), 'Full Name must be at least 3 characters');
      expect(Validators.validateName('Kiran'), isNull);
    });

    test('validatePassword enforces 8+ chars, uppercase, digit, and symbol', () {
      expect(Validators.validatePassword('123456'), isNotNull);
      expect(Validators.validatePassword('password123!'), isNotNull);
      expect(Validators.validatePassword('Password@123'), isNull);
    });
  });

  testWidgets('RegisterOtpScreen distributes a pasted 6-digit OTP across all 6 boxes', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => AuthProvider(),
        child: const MaterialApp(
          home: RegisterOtpScreen(
            email: 'tester@example.com',
            name: 'Nepal Tester',
            password: 'Password@123',
          ),
        ),
      ),
    );

    final fields = find.byType(TextFormField);
    expect(fields, findsNWidgets(6));

    // Simulate pasting a 6-digit OTP code into the first box.
    await tester.enterText(fields.first, '482915');
    await tester.pump();

    final expectedDigits = ['4', '8', '2', '9', '1', '5'];
    for (int i = 0; i < 6; i++) {
      final field = tester.widget<TextFormField>(fields.at(i));
      expect(field.controller?.text, expectedDigits[i]);
    }
  });

  test('ChatProvider and TripProvider clearState reset session memory cleanly', () {
    final chat = ChatProvider();
    chat.messages.add(
      MessageModel(
        text: 'Hello',
        sender: MessageSender.user,
        timestamp: DateTime.now(),
      ),
    );
    chat.clearState();
    expect(chat.messages, isEmpty);
    expect(chat.activeConversationId, isNull);

    final trips = TripProvider();
    trips.userTrips.add({'_id': 't1', 'destination': 'Pokhara'});
    trips.clearState();
    expect(trips.userTrips, isEmpty);
    expect(trips.errorMessage, isNull);
  });
}
