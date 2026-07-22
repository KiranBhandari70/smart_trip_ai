import 'package:flutter/material.dart';
import '../../../shared/widgets/app_background.dart';
import '../../../shared/widgets/card.dart';
import '../../../shared/widgets/custom_text_field.dart';
import '../../../shared/widgets/primary_button.dart';
import '../../../core/utils/validators.dart';
import 'login_screen.dart';

/// Reset Password Screen — shown after OTP is verified for forgot password.
/// Allows user to set a new password.
class ResetPasswordScreen extends StatefulWidget {
  final String email;
  final String otp;

  const ResetPasswordScreen({
    super.key,
    required this.email,
    required this.otp,
  });

  @override
  State<ResetPasswordScreen> createState() => _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends State<ResetPasswordScreen> {
  final _formKey = GlobalKey<FormState>();
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();

  bool _isLoading = false;
  bool _isSuccess = false;

  @override
  void dispose() {
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    super.dispose();
  }

  void _handleReset() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;

    setState(() => _isLoading = true);

    // TODO: Replace with actual API call to POST /api/auth/reset-password
    await Future.delayed(const Duration(seconds: 2));

    if (!mounted) return;
    setState(() {
      _isLoading = false;
      _isSuccess = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: AppBackground(
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 25, vertical: 30),
            child: Column(
              children: [
                const SizedBox(height: 60),

                Cards(
                  child: _isSuccess
                      ? _buildSuccessState()
                      : _buildFormState(),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildFormState() {
    return Form(
      key: _formKey,
      child: Column(
        children: [
          // Icon
          Container(
            width: 64,
            height: 64,
            decoration: BoxDecoration(
              color: Colors.green.shade50,
              shape: BoxShape.circle,
            ),
            child: Icon(
              Icons.lock_reset_rounded,
              size: 32,
              color: Colors.green.shade600,
            ),
          ),

          const SizedBox(height: 16),

          const Text(
            'Set New Password',
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w800,
              color: Colors.black87,
            ),
          ),

          const SizedBox(height: 6),

          Text(
            'Create a strong password for\n${widget.email}',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 12,
              color: Colors.grey.shade600,
              height: 1.4,
            ),
          ),

          const SizedBox(height: 24),

          CustomTextField(
            controller: _passwordController,
            hintText: 'New Password',
            prefixIcon: Icons.lock_person,
            obscureText: true,
            validator: Validators.validatePassword,
          ),

          const SizedBox(height: 16),

          CustomTextField(
            controller: _confirmPasswordController,
            hintText: 'Confirm New Password',
            prefixIcon: Icons.lock_person_outlined,
            obscureText: true,
            validator: (value) {
              if (value != _passwordController.text) {
                return 'Passwords do not match';
              }
              return Validators.validateRequired(value, 'Confirm Password');
            },
          ),

          const SizedBox(height: 8),

          // Password hint
          Align(
            alignment: Alignment.centerLeft,
            child: Text(
              '• Min 8 characters  • Uppercase  • Number  • Special character',
              style: TextStyle(
                fontSize: 10,
                color: Colors.grey.shade500,
                height: 1.5,
              ),
            ),
          ),

          const SizedBox(height: 24),

          PrimaryButton(
            title: 'Reset Password',
            onPressed: _handleReset,
            isLoading: _isLoading,
          ),
        ],
      ),
    );
  }

  Widget _buildSuccessState() {
    return Column(
      children: [
        // Animated success icon
        Container(
          width: 80,
          height: 80,
          decoration: BoxDecoration(
            color: Colors.green.shade50,
            shape: BoxShape.circle,
            border: Border.all(
              color: Colors.green.shade200,
              width: 2,
            ),
          ),
          child: Icon(
            Icons.check_circle_rounded,
            size: 46,
            color: Colors.green.shade500,
          ),
        ),

        const SizedBox(height: 20),

        const Text(
          'Password Reset!',
          style: TextStyle(
            fontSize: 22,
            fontWeight: FontWeight.w800,
            color: Colors.black87,
          ),
        ),

        const SizedBox(height: 10),

        Text(
          'Your password has been updated successfully.\nYou can now login with your new password.',
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 13,
            color: Colors.grey.shade600,
            height: 1.5,
          ),
        ),

        const SizedBox(height: 30),

        SizedBox(
          width: double.infinity,
          height: 45,
          child: ElevatedButton(
            onPressed: () {
              Navigator.of(context).pushAndRemoveUntil(
                MaterialPageRoute(builder: (_) => const LoginScreen()),
                (route) => false,
              );
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.indigo,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
            child: const Text(
              'Back to Login',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
          ),
        ),
      ],
    );
  }
}
