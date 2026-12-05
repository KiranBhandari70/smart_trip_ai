// This is the Sign Up screen where new users register for a Smart Trip AI account.
// It validates user details, sends an email verification OTP, or lets users sign up via Google.

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:smart_trip_ai/shared/widgets/card.dart';
import '../../../core/services/google_auth_service.dart';
import '../../../core/utils/validators.dart';
import '../../../shared/widgets/app_logo.dart';
import '../../../shared/widgets/custom_text_field.dart';
import '../../../shared/widgets/primary_button.dart';
import '../../../shared/widgets/app_background.dart';
import 'terms_and_conditions.dart';
import 'register_otp_screen.dart';
import '../providers/auth_provider.dart';
import '../../home/home_dashboard.dart';

// Stateful widget that renders the account creation form.
class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

// State class managing registration form controllers, OTP request logic, and Google Sign-In.
class _RegisterScreenState extends State<RegisterScreen> {
  // Form key, text controllers for name/email/passwords, and Google authentication service.
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();
  final GoogleAuthService _googleAuthService = GoogleAuthService();

  // Frees up memory used by the four text editing controllers when leaving the screen.
  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    super.dispose();
  }

  // Validates the sign-up form, sends a 6-digit OTP to the user's email, and opens RegisterOtpScreen.
  Future<void> _handleRegister() async {
    if (!_formKey.currentState!.validate()) return;

    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      // Request the backend to send a verification OTP to the entered email address.
      final response = await authProvider.sendOTP(
        _nameController.text.trim(),
        _emailController.text.trim(),
      );

      // Navigate to RegisterOtpScreen passing name, email, and password once OTP is sent.
      if (response["success"] == true) {
        if (!mounted) return;
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => RegisterOtpScreen(
              email: _emailController.text.trim(),
              name: _nameController.text.trim(),
              password: _passwordController.text,
            ),
          ),
        );
      } else {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(response["message"] ?? "Failed to send OTP"),
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text("Error: $e"),
        ),
      );
    }
  }

  // Allows new users to register and log in immediately using their Google account.
  Future<void> _handleGoogleSignIn() async {
    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      // Open the Google account chooser dialog.
      final user = await _googleAuthService.signIn();

      if (user == null) {
        return;
      }

      // Send the selected Google profile to our backend to create or sign into the account.
      final response = await authProvider.googleLogin(
        name: user.displayName ?? "Google User",
        email: user.email,
        googleId: user.id,
      );

      // Replace the registration screen with HomeDashboard on successful Google login.
      if (response["success"] == true) {
        if (!mounted) return;
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(
            builder: (context) => const HomeDashboard(),
          ),
        );
      } else {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(response["message"] ?? "Google Login failed on server"),
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text("Google Sign-In failed: $e"),
        ),
      );
    }
  }

  // Opens the TermsAndConditions screen when the user taps the Terms & Privacy Policy link.
  void termsAndConditions() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => const TermsAndConditions(),
      ),
    );
  }

  // Builds the registration screen UI with logo, form fields, terms link, and Google button.
  @override
  Widget build(BuildContext context) {
    final authProvider = Provider.of<AuthProvider>(context);
    return Scaffold(
      body: AppBackground(
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(25),
            child: Column(
              children: [
                // Top branding logo.
                const AppLogo(width: 150),
                Cards(
                  child: Form(
                    key: _formKey,
                    child: Column(
                      children: [
                        // Header title and tagline inside the registration card.
                        const Text(
                          "START YOUR JOURNEY",
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        const SizedBox(height: 2),
                        const Text(
                          "Plan Smart. Travel Better",
                          style: TextStyle(
                            fontSize: 11,
                          ),
                        ),
                        const SizedBox(height: 20),
                        // Full Name text field required for creating the user profile.
                        CustomTextField(
                          controller: _nameController,
                          hintText: "Full Name",
                          prefixIcon: Icons.person_4,
                          validator: (value) =>
                              Validators.validateRequired(value, 'Full Name'),
                        ),
                        const SizedBox(height: 16),
                        // Email input field with email regex validation.
                        CustomTextField(
                          controller: _emailController,
                          hintText: "Email",
                          prefixIcon: Icons.mark_email_read,
                          keyboardType: TextInputType.emailAddress,
                          validator: Validators.validateEmail,
                        ),
                        const SizedBox(height: 16),
                        // Password input field enforcing strong password rules.
                        CustomTextField(
                          controller: _passwordController,
                          hintText: "Password",
                          prefixIcon: Icons.lock_person,
                          obscureText: true,
                          validator: Validators.validatePassword,
                        ),
                        const SizedBox(height: 16),
                        // Confirm Password input field checking that both passwords match.
                        CustomTextField(
                          controller: _confirmPasswordController,
                          hintText: "Confirm Password",
                          prefixIcon: Icons.lock_person_outlined,
                          obscureText: true,
                          validator: (value) {
                            if (value != _passwordController.text) {
                              return 'Passwords do not match';
                            }
                            return Validators.validateRequired(
                              value,
                              'Confirm Password',
                            );
                          },
                        ),
                        const SizedBox(height: 16),
                        // Clickable RichText link that opens the Terms & Privacy Policy page.
                        RichText(
                          text: TextSpan(
                            style: const TextStyle(
                              color: Colors.blue,
                              fontSize: 10,
                            ),
                            children: [
                              const TextSpan(
                                text: "By continuing, you agree to our ",
                              ),
                              TextSpan(
                                text: "Terms & Privacy Policy",
                                style: const TextStyle(
                                  decoration: TextDecoration.underline,
                                  fontWeight: FontWeight.w600,
                                ),
                                recognizer: TapGestureRecognizer()
                                  ..onTap = () {
                                    termsAndConditions();
                                  },
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 16),
                        // Submit button to send the registration OTP.
                        PrimaryButton(
                          title: "Create Account",
                          onPressed: _handleRegister,
                          isLoading: authProvider.isLoading,
                        ),
                        const SizedBox(height: 10),
                        const Text("OR"),
                        const SizedBox(height: 10),
                        // Google Sign-In button as an alternative one-tap registration option.
                        OutlinedButton.icon(
                          onPressed: _handleGoogleSignIn,
                          icon: const Icon(Icons.g_mobiledata),
                          label: const Text("Continue with Google"),
                          style: OutlinedButton.styleFrom(
                            minimumSize: const Size(double.infinity, 45),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(15),
                            ),
                          ),
                        ),
                        // Link at the bottom to return to the Sign In screen if already registered.
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Text("Already have an account? "),
                            TextButton(
                              onPressed: () {
                                Navigator.pop(context);
                              },
                              child: const Text("Sign In"),
                            )
                          ],
                        )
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
