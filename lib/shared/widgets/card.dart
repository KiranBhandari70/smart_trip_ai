// This shared widget provides a rounded, semi-transparent white card container with a drop shadow.
// Forms on the Login, Register, OTP, and Terms screens use Cards to group inputs cleanly.

import 'package:flutter/material.dart';

// Stateless container widget that wraps any child widget inside a styled frosted-look card.
class Cards extends StatelessWidget {
  final Widget child;

  const Cards({
    super.key,
    required this.child,
  });

  // Builds a padded rounded Container with soft elevation shadow around the child content.
  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(30),
      margin: const EdgeInsets.only(top: 10),
      decoration: BoxDecoration(
        color: Colors.white54,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            blurRadius: 20,
            color: Colors.black12,
            offset: Offset(0, 8),
          ),
        ],
      ),
      child: child,
    );
  }
}
