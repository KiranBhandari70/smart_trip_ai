// This reusable button widget renders a full-width primary action button across forms in the app.
// When isLoading is true, it disables taps and replaces the button label with a spinning loader.

import 'package:flutter/material.dart';

// Stateless widget for main submit buttons like Login, Create Account, and Update Password.
class PrimaryButton extends StatelessWidget {
  // Button text label, tap callback function, and loading state flag.
  final String title;
  final VoidCallback onPressed;
  final bool isLoading;

  const PrimaryButton({
    super.key,
    required this.title,
    required this.onPressed,
    this.isLoading = false,
  });

  // Builds a 45px tall full-width ElevatedButton that swaps between a spinner and title text.
  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: 45,
      child: ElevatedButton(
        // Disable button presses while an async request is loading to prevent duplicate submissions.
        onPressed: isLoading ? null : onPressed,
        child: isLoading
            ? const SizedBox(

                height: 20,
                width: 20,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: Colors.white,
                ),
              )
            : Text(title),
      ),
    );
  }

}
