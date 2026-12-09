// This screen lets users request a password reset code by entering their account email address.
// Once the backend sends the OTP email, it navigates to ForgotPasswordOtpScreen to set a new password.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:smart_trip_ai/features/authentication/presentation/forgot_password_otp_screen.dart';
import 'package:smart_trip_ai/shared/widgets/card.dart';
import '../providers/auth_provider.dart';
import '../../../core/utils/validators.dart';
import '../../../shared/widgets/app_background.dart';
import '../../../shared/widgets/custom_text_field.dart';
import '../../../shared/widgets/primary_button.dart';

// Stateful widget representing the first step of the Forgot Password flow.
class ForgetPassword extends StatefulWidget {
  const ForgetPassword({super.key});

  @override
  State<ForgetPassword> createState() => _ForgetPasswordState();
}

// State class holding the email form controller and sending the OTP request through AuthProvider.
class _ForgetPasswordState extends State<ForgetPassword> {
  // Key for validating the email form and controller for reading the typed email address.
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();

  @override
  void dispose() {
    _emailController.dispose();
    super.dispose();
  }

  // Validates the email input, calls forgotPassword on AuthProvider, and opens the OTP reset screen.
  Future<void> _handleSendOtp() async {
    if (!_formKey.currentState!.validate()) return;

    final authProvider = Provider.of<AuthProvider>(context, listen: false);
    final cleanEmail = _emailController.text.trim().toLowerCase();

    try {
      // Ask the backend server to email a 6-digit password reset code.
      final response = await authProvider.forgotPassword(cleanEmail);

      if (!mounted) return;

      // Navigate to ForgotPasswordOtpScreen if the OTP email was sent successfully.
      if (response["success"] == true) {
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => ForgotPasswordOtpScreen(
              email: cleanEmail,
            ),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(response["message"] ?? "Failed to send code")),
        );
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Error: $e")),
      );
    }
  }

  // Builds the Forgot Password card with an email field, Send Code button, and Back to Login button.
  @override
  Widget build(BuildContext context) {
    final authProvider = Provider.of<AuthProvider>(context);
    return Scaffold(
      body: AppBackground(
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              children: [
                const SizedBox(height: 240),
                // Glassmorphic card wrapping the email form and action buttons.
                Cards(
                  child: Form(
                    key: _formKey,
                    child: Column(
                      children: [
                        // Title and helper description explaining how password recovery works.
                        const Text(
                          "Forgot Password",
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        const SizedBox(height: 2),
                        const Text(
                          "Enter your email address and we'll send you a code to reset your password.",
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 11),
                        ),
                        const SizedBox(height: 16),
                        // Email text field validated with Validators.validateEmail.
                        CustomTextField(
                          controller: _emailController,
                          hintText: "Email",
                          prefixIcon: Icons.mark_email_read,
                          keyboardType: TextInputType.emailAddress,
                          validator: Validators.validateEmail,
                        ),
                        const SizedBox(height: 16),
                        // Submit button that shows a spinner while sending the reset OTP.
                        PrimaryButton(
                          title: "Send Code",
                          isLoading: authProvider.isLoading,
                          onPressed: _handleSendOtp,
                        ),
                        // Button to pop back to the previous Login screen.
                        TextButton(
                          onPressed: () => Navigator.pop(context),
                          child: const Text("Back to Login"),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
