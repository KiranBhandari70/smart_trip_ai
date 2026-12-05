// This is the Login screen of Smart Trip AI where users sign in to access trip planning features.
// It supports standard email/password login, Google Sign-In, password recovery, and biometric login.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:smart_trip_ai/features/authentication/presentation/forgot_password_screen.dart';
import 'package:smart_trip_ai/shared/widgets/card.dart';
import 'package:smart_trip_ai/shared/widgets/app_background.dart';
import 'package:smart_trip_ai/shared/widgets/custom_text_field.dart';
import 'package:smart_trip_ai/shared/widgets/primary_button.dart';
import '../../../core/utils/validators.dart';
import '../../../shared/widgets/app_logo.dart';
import './register_screen.dart';
import '../../../core/services/biometric_service.dart';
import '../providers/auth_provider.dart';
import '../../home/home_dashboard.dart';
import '../../../core/services/google_auth_service.dart';


// Stateful widget that displays the main authentication form for returning users.
class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}


// State class managing form inputs, email login, Google Sign-In, and navigation links.
class _LoginScreenState extends State<LoginScreen> {
  // Form validation key, input controllers, and Google authentication helper service.
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final GoogleAuthService _googleAuthService = GoogleAuthService();

  // Disposes the email and password controllers when the Login screen is removed from memory.
  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  // Validates the form fields, sends login credentials to AuthProvider, and opens HomeDashboard.
  Future<void> _handleLogin() async {
    if (!_formKey.currentState!.validate()) return;

    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      // Authenticate email and password with the backend API and store the returned token.
      final response = await authProvider.login(
        _emailController.text.trim(),
        _passwordController.text,
      );

      // Show a success message and replace LoginScreen with HomeDashboard if login succeeded.
      if (response["success"] == true) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text("Login Successful"),
          ),
        );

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
            content: Text(response["message"] ?? "Login failed"),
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


  // Launches Google Sign-In, sends the Google account info to our backend, and navigates home.
  Future<void> _handleGoogleSignIn() async {
    final authProvider = Provider.of<AuthProvider>(context, listen: false);
    try {
      // Open the native Google account picker dialog.
      final user = await _googleAuthService.signIn();

      // Stop quietly if the user closed the Google picker without choosing an account.
      if (user == null) return;

      // Exchange the selected Google profile with our backend for a Smart Trip AI session token.
      final response = await authProvider.googleLogin(
        name: user.displayName ?? "Google User",
        email: user.email,
        googleId: user.id,
      );

      // Navigate to HomeDashboard once backend Google login succeeds.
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
            content: Text(response["message"] ?? "Google Login failed"),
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


  // Navigates to the ForgetPassword screen so the user can recover their password via OTP.
  void forgetPassword() {
    Navigator.push(context,
      MaterialPageRoute(builder: (context) => const ForgetPassword(),),);
  }

    // Builds the full login page with logo, form card, Google login button, Sign Up link, and biometrics.
    @override
    Widget build(BuildContext context) {
      final authProvider = Provider.of<AuthProvider>(context);

      return Scaffold(
          body: AppBackground(
              child: SafeArea(
                  child: SingleChildScrollView(
                      padding: const EdgeInsets.all(30),
                      child: Column(
                        children: [
                          // Display the Smart Trip AI logo at the top of the screen.
                          const AppLogo(width: 160),

                          // Main frosted card containing the login form and buttons.
                          Cards(
                            child: Form(
                              key: _formKey,
                              child: Column(
                                children: [

                                  // Welcome title and subtitle text.
                                  const Text(
                                    "Welcome Back!",
                                    style: TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.w800,
                                    ),
                                  ),

                                  const SizedBox(height: 2),

                                  const Text(
                                    "Continue planning your next adventure.",
                                    style: TextStyle(fontSize: 11,),
                                  ),

                                  const SizedBox(height: 16),

                                  // Email address input field with format validation.
                                  CustomTextField(
                                    controller: _emailController,
                                    hintText: "Email",
                                    prefixIcon: Icons.mark_email_read,
                                    keyboardType: TextInputType.emailAddress,
                                    validator: Validators.validateEmail,
                                    textInputAction: TextInputAction.next,
                                  ),

                                  const SizedBox (height: 16),

                                  // Password input field with show/hide eye toggle.
                                  CustomTextField(
                                    controller: _passwordController,
                                    hintText: "Password",
                                    prefixIcon: Icons.lock_person,
                                    obscureText: true,
                                    validator: Validators.validatePassword,
                                  ),

                                  const SizedBox(height: 16),

                                  // Right-aligned Forgot Password link.
                                  Align(
                                    alignment: Alignment.centerRight,
                                    child: GestureDetector(
                                      onTap: () {
                                        forgetPassword();
                                      },
                                      child: const Text(
                                        "Forgot Password?",
                                        style: TextStyle(
                                          color: Colors.blueAccent,
                                          fontSize: 12,
                                        ),
                                      ),
                                    ),
                                  ),


                                  const SizedBox(height: 16),

                                  // Primary Login button that displays a loading spinner during API requests.
                                  PrimaryButton(
                                    title: "Login",
                                    isLoading: authProvider.isLoading,
                                    onPressed: _handleLogin,
                                  ),

                                  const SizedBox(height: 10),

                                  const Text("OR"),

                                  const SizedBox(height: 10),

                                  // Outlined button to sign in quickly with a Google account.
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

                                  const SizedBox(height: 10),

                                  // Link at the bottom of the card for new users to open RegisterScreen.
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.center,

                                    children: [
                                      const Text("Don't have an account? ",
                                        style: TextStyle(
                                          fontSize: 12,
                                        ),
                                      ),

                                      TextButton(
                                        onPressed: () {
                                          Navigator.push(context,
                                            MaterialPageRoute(
                                              builder: (
                                                  context) => const RegisterScreen(),
                                            ),
                                          );
                                        },
                                        child: const Text("Sign Up",
                                          style: TextStyle(
                                            fontSize: 12,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(height: 16),
                          // Show the fingerprint biometric login button if enabled by the last logged-in user.
                          if (authProvider.biometricEnabled)
                            const Biometric(),
                        ],
                      )
                  )
              )
          )
      );
    }

  }
