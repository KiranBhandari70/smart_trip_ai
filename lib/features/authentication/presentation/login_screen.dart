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
import '../../../features/home/presentation/home_dashboard.dart';
import '../../../core/services/google_auth_service.dart';


class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}


class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final GoogleAuthService _googleAuthService = GoogleAuthService();

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _handleLogin() async {
    if (!_formKey.currentState!.validate()) return;

    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      final response = await authProvider.login(
        _emailController.text.trim(),
        _passwordController.text,
      );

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


  Future<void> _handleGoogleSignIn() async {
    final authProvider = Provider.of<AuthProvider>(context, listen: false);
    try {
      final user = await _googleAuthService.signIn();

      if (user == null) return;

      final response = await authProvider.googleLogin(
        name: user.displayName ?? "Google User",
        email: user.email,
        googleId: user.id,
      );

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


  void forgetPassword() {
    Navigator.push(context,
      MaterialPageRoute(builder: (context) => const ForgetPassword(),),);
  }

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
                          const AppLogo(width: 160),

                          Cards(
                            child: Form(
                              key: _formKey,
                              child: Column(
                                children: [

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

                                  CustomTextField(
                                    controller: _emailController,
                                    hintText: "Email",
                                    prefixIcon: Icons.mark_email_read,
                                    keyboardType: TextInputType.emailAddress,
                                    validator: Validators.validateEmail,
                                    textInputAction: TextInputAction.next,
                                  ),

                                  const SizedBox (height: 16),

                                  CustomTextField(
                                    controller: _passwordController,
                                    hintText: "Password",
                                    prefixIcon: Icons.lock_person,
                                    obscureText: true,
                                    validator: Validators.validatePassword,
                                  ),

                                  const SizedBox(height: 16),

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

                                  PrimaryButton(
                                    title: "Login",
                                    isLoading: authProvider.isLoading,
                                    onPressed: _handleLogin,
                                  ),

                                  const SizedBox(height: 10),

                                  const Text("OR"),

                                  const SizedBox(height: 10),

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