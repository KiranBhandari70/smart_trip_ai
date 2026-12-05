// This reusable widget displays the Smart Trip AI brand logo image at a customizable width.
// It is used on authentication screens and inside the navigation drawer header.

import 'package:flutter/material.dart';
import '../../core/constants/asset_paths.dart';

// Stateless widget that loads the app logo PNG from AssetPaths.logo.
class AppLogo extends StatelessWidget {
  // Desired width of the rendered logo image, defaulting to 100 pixels.
  final double width;

  const AppLogo({
    super.key,
    this.width = 100,
  });

  // Builds the Image.asset widget scaled to the requested width.
  @override
  Widget build(BuildContext context) {
    return Image.asset(
      AssetPaths.logo,
      width: width,
    );
  }
}
