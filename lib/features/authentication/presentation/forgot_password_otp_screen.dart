import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:smart_trip_ai/providers/auth_provider.dart';
import '../../../core/utils/validators.dart';
import '../../../shared/widgets/app_background.dart';
import '../../../shared/widgets/card.dart';
import '../../../shared/widgets/custom_text_field.dart';
import '../../../shared/widgets/primary_button.dart';
import '../../../shared/widgets/app_logo.dart';

class ForgotPasswordOtpScreen extends StatefulWidget {
  final String email;

  const ForgotPasswordOtpScreen({
    super.key,
    required this.email,
  });

  @override
  State<ForgotPasswordOtpScreen> createState() => _ForgotPasswordOtpScreenState();
}

class _ForgotPasswordOtpScreenState extends State<ForgotPasswordOtpScreen>
    with SingleTickerProviderStateMixin {
  final List<TextEditingController> _otpControllers =
      List.generate(6, (_) => TextEditingController());
  final List<FocusNode> _focusNodes =
      List.generate(6, (_) => FocusNode());
  
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();
  final _formKey = GlobalKey<FormState>();

  late AnimationController _shakeController;
  late Animation<double> _shakeAnimation;

  bool _isResending = false;
  int _resendCountdown = 60;
  Timer? _resendTimer;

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
    _startResendTimer();
  }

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

  String get _otpValue => _otpControllers.map((c) => c.text).join();

  void _onDigitChanged(int index, String value) {
    if (value.isNotEmpty && index < 5) {
      FocusScope.of(context).requestFocus(_focusNodes[index + 1]);
    } else if (value.isEmpty && index > 0) {
      FocusScope.of(context).requestFocus(_focusNodes[index - 1]);
    }
    setState(() {});
  }

  Future<void> _handleResetPassword() async {
    final otp = _otpValue;
    if (otp.length < 6) {
      _showSnackBar('Please enter the 6-digit code.', isError: true);
      _shakeController.forward(from: 0);
      return;
    }

    if (!_formKey.currentState!.validate()) return;

    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      final response = await authProvider.resetPassword(
        email: widget.email,
        otp: otp,
        password: _passwordController.text,
      );

      if (!mounted) return;

      if (response["success"] == true) {
        _showSnackBar('Password reset successfully! Please login.', isError: false);
        Future.delayed(const Duration(seconds: 1), () {
          if (!mounted) return;
          Navigator.of(context).popUntil((route) => route.isFirst);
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

  Future<void> _handleResend() async {
    if (_resendCountdown > 0 || _isResending) return;
    setState(() => _isResending = true);
    
    final authProvider = Provider.of<AuthProvider>(context, listen: false);

    try {
      final response = await authProvider.forgotPassword(widget.email);
      if (!mounted) return;
      setState(() => _isResending = false);
      if (response["success"] == true) {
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

  void _showSnackBar(String message, {bool isError = false}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: isError ? Colors.redAccent : Colors.green.shade600,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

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
                const AppLogo(width: 120),
                Cards(
                  child: Form(
                    key: _formKey,
                    child: Column(
                      children: [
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
                        
                        // OTP Input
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
                        
                        // New Password Fields
                        CustomTextField(
                          controller: _passwordController,
                          hintText: "New Password",
                          prefixIcon: Icons.lock_outline,
                          obscureText: true,
                          validator: Validators.validatePassword,
                        ),
                        const SizedBox(height: 16),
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
                        PrimaryButton(
                          title: 'Update Password',
                          onPressed: _handleResetPassword,
                          isLoading: authProvider.isLoading,
                        ),
                        
                        const SizedBox(height: 20),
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

  Widget _buildOtpBox(int index) {
    return SizedBox(
      width: 40,
      height: 48,
      child: TextFormField(
        controller: _otpControllers[index],
        focusNode: _focusNodes[index],
        keyboardType: TextInputType.number,
        textAlign: TextAlign.center,
        maxLength: 1,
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
