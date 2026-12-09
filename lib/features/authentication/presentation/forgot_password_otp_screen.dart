// This screen lets the user enter the 6-digit password reset OTP sent to their email
// along with a new password and confirmation to finish resetting a forgotten password.

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import '../../../core/utils/validators.dart';
import '../../../shared/widgets/app_background.dart';
import '../../../shared/widgets/card.dart';
import '../../../shared/widgets/custom_text_field.dart';
import '../../../shared/widgets/primary_button.dart';
import '../../../shared/widgets/app_logo.dart';
import '../providers/auth_provider.dart';
import 'login_screen.dart';

// Stateful screen that receives the user's email address from the Forgot Password screen.
class ForgotPasswordOtpScreen extends StatefulWidget {
  final String email;

  const ForgotPasswordOtpScreen({
    super.key,
    required this.email,
  });

  @override
  State<ForgotPasswordOtpScreen> createState() => _ForgotPasswordOtpScreenState();
}

// State class managing the 6 OTP boxes, password fields, shake animation, and resend countdown timer.
class _ForgotPasswordOtpScreenState extends State<ForgotPasswordOtpScreen>
    with SingleTickerProviderStateMixin {
  // Six text controllers and focus nodes so each digit of the OTP has its own input box.
  final List<TextEditingController> _otpControllers =
      List.generate(6, (_) => TextEditingController());
  final List<FocusNode> _focusNodes =
      List.generate(6, (_) => FocusNode());
  
  // Controllers and form key for validating the new password and confirm password fields.
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();
  final _formKey = GlobalKey<FormState>();

  // Animation controller and tween that shake the OTP boxes horizontally when an invalid code is entered.
  late AnimationController _shakeController;
  late Animation<double> _shakeAnimation;

  // State variables for tracking OTP resend requests and the 60-second cooldown timer.
  bool _isResending = false;
  int _resendCountdown = 60;
  Timer? _resendTimer;

  // Sets up the horizontal shake animation and starts the 60-second resend countdown when opened.
  @override
  void initState() {
    super.initState();
    _shakeController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 500),
    );
    _shakeAnimation = Tween<double>(begin: 0, end: 10).animate(
      CurvedAnimation(parent: _shakeController, curve: Curves.elasticIn),
    );
    for (int i = 0; i < 6; i++) {
      _focusNodes[i].onKeyEvent = (node, event) {
        if (event is KeyDownEvent &&
            event.logicalKey == LogicalKeyboardKey.backspace &&
            _otpControllers[i].text.isEmpty &&
            i > 0) {
          _otpControllers[i - 1].clear();
          _focusNodes[i - 1].requestFocus();
          setState(() {});
          return KeyEventResult.handled;
        }
        return KeyEventResult.ignored;
      };
    }
    _startResendTimer();
  }

  // Cleans up all controllers, focus nodes, animations, and timers when leaving the screen.
  @override
  void dispose() {
    for (final c in _otpControllers) { c.dispose(); }
    for (final f in _focusNodes) { f.dispose(); }
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    _shakeController.dispose();
    _resendTimer?.cancel();
    super.dispose();
  }

  // Starts a 1-second periodic timer that counts down from 60 before allowing a new OTP request.
  void _startResendTimer() {
    _resendCountdown = 60;
    _resendTimer?.cancel();
    _resendTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (!mounted) { timer.cancel(); return; }
      setState(() {
        if (_resendCountdown > 0) {
          _resendCountdown--;
        } else {
          timer.cancel();
        }
      });
    });
  }

  // Combines the text inside all 6 individual OTP boxes into a single 6-digit string.
  String get _otpValue => _otpControllers.map((c) => c.text).join();

  // Moves cursor focus forward, handles single-digit overwrites, and distributes pasted 6-digit OTPs.
  void _onDigitChanged(int index, String value) {
    final digits = value.replaceAll(RegExp(r'\D'), '');
    if (digits.length >= 3) {
      final startIdx = digits.length >= 6 ? 0 : index;
      for (int i = 0; i < digits.length && (startIdx + i) < 6; i++) {
        _otpControllers[startIdx + i].text = digits[i];
      }
      final targetFocus = (startIdx + digits.length - 1).clamp(0, 5);
      FocusScope.of(context).requestFocus(_focusNodes[targetFocus]);
      setState(() {});
      return;
    }
    if (digits.isNotEmpty) {
      final latestDigit = digits[digits.length - 1];
      if (_otpControllers[index].text != latestDigit) {
        _otpControllers[index].text = latestDigit;
        _otpControllers[index].selection =
            const TextSelection.collapsed(offset: 1);
      }
      if (index < 5) {
        FocusScope.of(context).requestFocus(_focusNodes[index + 1]);
      }
    } else if (digits.isEmpty && index > 0) {
      FocusScope.of(context).requestFocus(_focusNodes[index - 1]);
    }
    setState(() {});
  }

  // Validates the 6-digit OTP and new password fields, then calls AuthProvider to reset the password.
  Future<void> _handleResetPassword() async {
    final otp = _otpValue;
    // Shake the OTP row and show an error if fewer than 6 digits were entered.
    if (otp.length < 6) {
      _showSnackBar('Please enter the 6-digit code.', isError: true);
      _shakeController.forward(from: 0);
      return;
    }

    // Validate the new password and confirm password fields before calling the API.
    if (!_formKey.currentState!.validate()) return;

    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      // Send the email, 6-digit OTP, and new password to the backend reset endpoint.
      final response = await authProvider.resetPassword(
        email: widget.email,
        otp: otp,
        password: _passwordController.text,
      );

      if (!mounted) return;

      // On success, show a green confirmation message and return cleanly to the Login screen.
      if (response["success"] == true) {
        _showSnackBar('Password reset successfully! Please login.', isError: false);
        Future.delayed(const Duration(milliseconds: 600), () {
          if (!mounted) return;
          Navigator.of(context).pushAndRemoveUntil(
            MaterialPageRoute(builder: (_) => const LoginScreen()),
            (route) => false,
          );
        });
      } else {
        _showSnackBar(response["message"] ?? 'Reset failed', isError: true);
        _shakeController.forward(from: 0);
      }
    } catch (e) {
      if (!mounted) return;
      _showSnackBar('An error occurred: $e', isError: true);
    }
  }

  // Requests a fresh 6-digit reset OTP from the backend once the countdown reaches zero.
  Future<void> _handleResend() async {
    if (_resendCountdown > 0 || _isResending) return;
    setState(() => _isResending = true);
    
    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      // Trigger the forgotPassword API again to email a new code.
      final response = await authProvider.forgotPassword(widget.email);
      if (!mounted) return;
      setState(() => _isResending = false);
      if (response["success"] == true) {
        // Clear old OTP boxes, focus the first box, and restart the 60-second timer.
        for (final c in _otpControllers) { c.clear(); }
        FocusScope.of(context).requestFocus(_focusNodes[0]);
        _startResendTimer();
        _showSnackBar('A new code has been sent to ${widget.email}');
      } else {
        _showSnackBar(response["message"] ?? 'Failed to resend code', isError: true);
      }
    } catch (e) {
      if (!mounted) return;
      setState(() => _isResending = false);
      _showSnackBar('An error occurred: $e', isError: true);
    }
  }

  // Displays a floating green or red SnackBar notification at the bottom of the screen.
  void _showSnackBar(String message, {bool isError = false}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: isError ? Colors.redAccent : Colors.green.shade600,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  // Builds the reset password UI with the app logo, OTP boxes, password inputs, and submit button.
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
                // Top Smart Trip AI logo above the form card.
                const AppLogo(width: 120),
                Cards(
                  child: Form(
                    key: _formKey,
                    child: Column(
                      children: [
                        // Card heading and instructions showing which email received the code.
                        const Text(
                          'Reset Password',
                          style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Enter the 6-digit code sent to\n${widget.email}',
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 12, color: Colors.grey.shade600),
                        ),
                        const SizedBox(height: 20),
                        
                        // Row of 6 single-digit OTP input boxes wrapped in the shake animation.
                        AnimatedBuilder(
                          animation: _shakeAnimation,
                          builder: (context, child) => Transform.translate(
                            offset: Offset(_shakeAnimation.value * (_shakeController.status == AnimationStatus.forward ? 1 : -1), 0),
                            child: child,
                          ),
                          child: Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: List.generate(6, (index) => _buildOtpBox(index)),
                          ),
                        ),
                        
                        const SizedBox(height: 24),
                        
                        // New password input field with strong password validation.
                        CustomTextField(
                          controller: _passwordController,
                          hintText: "New Password",
                          prefixIcon: Icons.lock_outline,
                          obscureText: true,
                          validator: Validators.validatePassword,
                        ),
                        const SizedBox(height: 16),
                        // Confirm password input field checking that both passwords match.
                        CustomTextField(
                          controller: _confirmPasswordController,
                          hintText: "Confirm Password",
                          prefixIcon: Icons.lock_reset,
                          obscureText: true,
                          validator: (value) {
                            if (value != _passwordController.text) {
                              return 'Passwords do not match';
                            }
                            return Validators.validateRequired(value, 'Confirm Password');
                          },
                        ),
                        
                        const SizedBox(height: 24),
                        // Primary action button that submits the OTP and new password.
                        PrimaryButton(
                          title: 'Update Password',
                          onPressed: _handleResetPassword,
                          isLoading: authProvider.isLoading,
                        ),
                        
                        const SizedBox(height: 20),
                        // Countdown timer and Resend link row at the bottom of the card.
                        _buildResendSection(),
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

  // Builds the bottom row showing either the remaining resend seconds or a tappable Resend button.
  Widget _buildResendSection() {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const Text("Didn't receive the code? ", style: TextStyle(fontSize: 12)),
        _resendCountdown > 0
            ? Text('Resend in ${_resendCountdown}s', style: const TextStyle(fontSize: 12, color: Colors.grey))
            : GestureDetector(
                onTap: _handleResend,
                child: _isResending
                    ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Text('Resend', style: TextStyle(fontSize: 12, color: Colors.indigo, fontWeight: FontWeight.bold)),
              ),
      ],
    );
  }

  // Builds a single numeric text box for one digit of the 6-digit OTP code.
  Widget _buildOtpBox(int index) {
    return SizedBox(
      width: 40,
      height: 48,
      child: TextFormField(
        controller: _otpControllers[index],
        focusNode: _focusNodes[index],
        keyboardType: TextInputType.number,
        textAlign: TextAlign.center,
        inputFormatters: [FilteringTextInputFormatter.digitsOnly],
        onChanged: (val) => _onDigitChanged(index, val),
        decoration: InputDecoration(
          counterText: '',
          contentPadding: EdgeInsets.zero,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
        ),
      ),
    );
  }
}
