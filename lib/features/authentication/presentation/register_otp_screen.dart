// This screen verifies a new user's email address using a 6-digit OTP code during registration.
// Once the code is verified by the backend, the account is created and the user is logged in.

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../../../shared/widgets/app_background.dart';
import '../../../shared/widgets/card.dart';
import '../../../shared/widgets/primary_button.dart';
import '../../../shared/widgets/app_logo.dart';
import '../../home/home_dashboard.dart';

// Stateful screen that receives the pending name, email, and password from RegisterScreen.
class RegisterOtpScreen extends StatefulWidget {
  final String email;
  final String name;
  final String password;

  const RegisterOtpScreen({
    super.key,
    required this.email,
    required this.name,
    required this.password,
  });

  @override
  State<RegisterOtpScreen> createState() => _RegisterOtpScreenState();
}

// State class handling the 6 OTP digit inputs, error shake animation, verification API call, and resend timer.
class _RegisterOtpScreenState extends State<RegisterOtpScreen>
    with SingleTickerProviderStateMixin {
  // Six text controllers and focus nodes for the six individual OTP digit boxes.
  final List<TextEditingController> _controllers =
      List.generate(6, (_) => TextEditingController());
  final List<FocusNode> _focusNodes =
      List.generate(6, (_) => FocusNode());

  // Animation controller and tween used to shake the OTP boxes when verification fails.
  late AnimationController _shakeController;
  late Animation<double> _shakeAnimation;

  // Tracks whether a new OTP is currently being sent and manages the 60-second cooldown timer.
  bool _isResending = false;

  int _resendCountdown = 60;
  Timer? _resendTimer;

  // Configures the horizontal shake animation and starts the initial 60-second resend timer.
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
            _controllers[i].text.isEmpty &&
            i > 0) {
          _controllers[i - 1].clear();
          _focusNodes[i - 1].requestFocus();
          setState(() {});
          return KeyEventResult.handled;
        }
        return KeyEventResult.ignored;
      };
    }

    _startResendTimer();
  }

  // Disposes all OTP controllers, focus nodes, animation resources, and timers on exit.
  @override
  void dispose() {
    for (final c in _controllers) { c.dispose(); }
    for (final f in _focusNodes) { f.dispose(); }
    _shakeController.dispose();
    _resendTimer?.cancel();
    super.dispose();
  }

  // Counts down from 60 seconds one second at a time before enabling the Resend OTP button.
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

  // Joins the 6 single-character text fields into one complete 6-digit OTP string.
  String get _otpValue =>
      _controllers.map((c) => c.text).join();

  // Automatically shifts focus, handles single-digit overwrites, and distributes pasted 6-digit OTPs.
  void _onDigitChanged(int index, String value) {
    final digits = value.replaceAll(RegExp(r'\D'), '');
    if (digits.length >= 3) {
      final startIdx = digits.length >= 6 ? 0 : index;
      for (int i = 0; i < digits.length && (startIdx + i) < 6; i++) {
        _controllers[startIdx + i].text = digits[i];
      }
      final targetFocus = (startIdx + digits.length - 1).clamp(0, 5);
      FocusScope.of(context).requestFocus(_focusNodes[targetFocus]);
      setState(() {});
      return;
    }
    if (digits.isNotEmpty) {
      final latestDigit = digits[digits.length - 1];
      if (_controllers[index].text != latestDigit) {
        _controllers[index].text = latestDigit;
        _controllers[index].selection =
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

  // Checks that all 6 digits are filled and calls verifyAndRegister on AuthProvider.
  void _handleVerify() async {
    final otp = _otpValue;

    // Warn the user and shake the OTP boxes if any digit is missing.
    if (otp.length < 6) {
      _showSnackBar('Please enter all 6 digits of the OTP.', isError: true);
      _shakeController.forward(from: 0);
      return;
    }

    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      // Submit name, email, password, and OTP to create the account and receive a JWT token.
      final response = await authProvider.verifyAndRegister(
        name: widget.name,
        email: widget.email,
        password: widget.password,
        otp: otp,
      );

      if (!mounted) return;

      // When verification succeeds, navigate straight to HomeDashboard and clear the auth stack.
      if (response["success"] == true) {
        _showSnackBar('Account verified! Welcome to Smart Trip AI.', isError: false);
        Future.delayed(const Duration(milliseconds: 600), () {
          if (!mounted) return;
          Navigator.of(context).pushAndRemoveUntil(
            MaterialPageRoute(builder: (_) => const HomeDashboard()),
            (route) => false,
          );
        });
      } else {
        _showSnackBar(response["message"] ?? 'Verification failed', isError: true);
        _shakeController.forward(from: 0);
      }
    } catch (e) {
      if (!mounted) return;
      _showSnackBar('An error occurred: $e', isError: true);
    }
  }

  // Sends a brand new 6-digit OTP email and resets the input boxes and countdown timer.
  void _handleResend() async {
    if (_resendCountdown > 0 || _isResending) return;

    setState(() => _isResending = true);
    
    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      // Request a fresh registration OTP from the backend server.
      final response = await authProvider.sendOTP(
        widget.name,
        widget.email,
      );

      if (!mounted) return;
      setState(() => _isResending = false);

      if (response["success"] == true) {
        // Clear any previously entered digits and focus the first OTP box again.
        for (final c in _controllers) { c.clear(); }
        FocusScope.of(context).requestFocus(_focusNodes[0]);
        _startResendTimer();
        _showSnackBar('A new OTP has been sent to ${widget.email}');
      } else {
        _showSnackBar(response["message"] ?? 'Failed to resend OTP', isError: true);
      }
    } catch (e) {
      if (!mounted) return;
      setState(() => _isResending = false);
      _showSnackBar('An error occurred: $e', isError: true);
    }
  }

  // Helper method to display rounded floating SnackBar alerts for success or error states.
  void _showSnackBar(String message, {bool isError = false}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: isError ? Colors.redAccent : Colors.green.shade600,
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    );
  }

  // Builds the email verification UI with mail icon badge, 6 OTP boxes, verify button, and resend controls.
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
                // App logo displayed above the verification card.
                const AppLogo(width: 130),

                Cards(
                  child: Column(
                    children: [
                      // Circular indigo badge with an email read icon.
                      Container(
                        width: 64,
                        height: 64,
                        decoration: BoxDecoration(
                          color: Colors.indigo.shade50,
                          shape: BoxShape.circle,
                        ),
                        child: Icon(
                          Icons.mark_email_read_rounded,
                          size: 32,
                          color: Colors.indigo.shade600,
                        ),
                      ),

                      const SizedBox(height: 16),

                      // Heading and target email address display.
                      const Text(
                        'Verify Your Email',
                        style: TextStyle(
                          fontSize: 20,
                          fontWeight: FontWeight.w800,
                          color: Colors.black87,
                        ),
                      ),

                      const SizedBox(height: 8),

                      Text(
                        'We\'ve sent a 6-digit code to',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          fontSize: 12,
                          color: Colors.grey.shade600,
                        ),
                      ),

                      const SizedBox(height: 2),

                      Text(
                        widget.email,
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: Colors.indigo,
                        ),
                      ),

                      const SizedBox(height: 28),

                      // Animated row of 6 OTP boxes that shakes when an invalid OTP is submitted.
                      AnimatedBuilder(
                        animation: _shakeAnimation,
                        builder: (context, child) => Transform.translate(
                          offset: Offset(
                            _shakeAnimation.value *
                                (_shakeController.status ==
                                        AnimationStatus.forward
                                    ? 1
                                    : -1),
                            0,
                          ),
                          child: child,
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: List.generate(6, (index) => _buildOtpBox(index)),
                        ),
                      ),

                      const SizedBox(height: 28),

                      // Button to verify the entered OTP and finish creating the account.
                      PrimaryButton(
                        title: 'Verify & Create Account',
                        onPressed: _handleVerify,
                        isLoading: authProvider.isLoading,
                      ),

                      const SizedBox(height: 20),

                      // Resend OTP row showing either the live countdown timer or a tappable Resend OTP link.
                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(
                            "Didn't receive the code? ",
                            style: TextStyle(
                              fontSize: 12,
                              color: Colors.grey.shade600,
                            ),
                          ),
                          _resendCountdown > 0
                              ? Text(
                                  'Resend in ${_resendCountdown}s',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: Colors.grey.shade400,
                                    fontWeight: FontWeight.w600,
                                  ),
                                )
                              : GestureDetector(
                                  onTap: _handleResend,
                                  child: _isResending
                                      ? const SizedBox(
                                          width: 14,
                                          height: 14,
                                          child: CircularProgressIndicator(
                                              strokeWidth: 2),
                                        )
                                      : const Text(
                                          'Resend OTP',
                                          style: TextStyle(
                                            fontSize: 12,
                                            color: Colors.indigo,
                                            fontWeight: FontWeight.w700,
                                          ),
                                        ),
                                ),
                        ],
                      ),

                      const SizedBox(height: 12),

                      // Back link allowing the user to return to RegisterScreen if they typed the wrong email.
                      GestureDetector(
                        onTap: () => Navigator.pop(context),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(Icons.arrow_back_ios_new_rounded,
                                size: 12, color: Colors.grey.shade500),
                            const SizedBox(width: 4),
                            Text(
                              'Wrong email? Go back',
                              style: TextStyle(
                                fontSize: 12,
                                color: Colors.grey.shade500,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // Builds one styled OTP digit input box that highlights in indigo once a number is typed.
  Widget _buildOtpBox(int index) {
    final isFilled = _controllers[index].text.isNotEmpty;

    return SizedBox(
      width: 44,
      height: 52,
      child: TextFormField(
        controller: _controllers[index],
        focusNode: _focusNodes[index],
        keyboardType: TextInputType.number,
        textAlign: TextAlign.center,
        style: const TextStyle(
          fontSize: 20,
          fontWeight: FontWeight.bold,
          color: Colors.indigo,
        ),
        inputFormatters: [FilteringTextInputFormatter.digitsOnly],
        onChanged: (val) => _onDigitChanged(index, val),
        decoration: InputDecoration(
          counterText: '',
          contentPadding: EdgeInsets.zero,
          filled: true,
          fillColor: isFilled
              ? Colors.indigo.shade50
              : Colors.white.withValues(alpha: 0.7),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
            borderSide: BorderSide(
              color: isFilled ? Colors.indigo.shade400 : Colors.black12,
              width: 1.5,
            ),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
            borderSide: BorderSide(
              color: Colors.indigo.shade600,
              width: 2,
            ),
          ),
        ),
      ),
    );
  }
}
