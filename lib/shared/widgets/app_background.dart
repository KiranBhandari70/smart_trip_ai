// This shared widget renders a soft pastel gradient background with glowing circular color blobs.
// Authentication and onboarding screens wrap their content inside AppBackground for a modern visual look.

import 'package:flutter/material.dart';

// Stateless wrapper widget that paints a gradient backdrop behind its child widget.
class AppBackground extends StatelessWidget {
  final Widget child;

  const AppBackground({
    super.key,
    required this.child,
  });

  // Builds the full-screen gradient container layered with decorative blurred circles and the screen content.
  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      height: double.infinity,
      // Diagonal pastel gradient blending soft slate, sky blue, and mint tones.
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          colors: [
            Color(0xFFF8FAFC),
            Color(0xFFE0F2FE),
            Color(0xFFF0FDFA),
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
      ),
      child: Stack(
        fit: StackFit.expand,
        children: [
          // Top-right sky-blue decorative glow circle.
          Positioned(
            top: -120,
            right: -100,
            child: _softBlob(
              size: 320,
              color: const Color(0xFF38BDF8),
            ),
          ),
          // Bottom-left emerald-green decorative glow circle.
          Positioned(
            bottom: -140,
            left: -120,
            child: _softBlob(
              size: 350,
              color: const Color(0xFF34D399),
            ),
          ),
          // Middle-left soft indigo accent glow circle.
          Positioned(
            top: 250,
            left: -80,
            child: _softBlob(
              size: 180,
              color: const Color(0xFF818CF8),
            ),
          ),
          // Foreground page content placed above the decorative background layers.
          child,
        ],
      ),
    );
  }

  // Helper method that creates a translucent circular container with a wide blurred shadow glow.
  Widget _softBlob({
    required double size,
    required Color color,
  }) {

    return Container(
      width: size,
      height: size,

      decoration: BoxDecoration(
        shape: BoxShape.circle,

        color: color.withValues(
          alpha: 0.12,
        ),

        boxShadow: [

          BoxShadow(
            color: color.withValues(
              alpha: 0.20,
            ),

            blurRadius: 120,
            spreadRadius: 40,
          ),

        ],
      ),
    );
  }
}
