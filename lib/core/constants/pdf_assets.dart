import 'dart:typed_data';
import 'dart:typed_data';

import 'package:flutter/services.dart';
import 'package:pdf/widgets.dart' as pw;

class PdfAssets {
  PdfAssets._();

  static late pw.Font regular;
  static late pw.Font bold;

  static late pw.MemoryImage logo;

  static bool _initialized = false;

  static Future<void> initialize() async {
    if (_initialized) return;

    // Fonts
    regular = pw.Font.ttf(
      await rootBundle.load("assets/fonts/Poppins-Regular.ttf"),
    );

    bold = pw.Font.ttf(
      await rootBundle.load("assets/fonts/Poppins-Bold.ttf"),
    );

    // Logo
    final ByteData logoData =
    await rootBundle.load("assets/logo.png");

    logo = pw.MemoryImage(
      logoData.buffer.asUint8List(),
    );

    _initialized = true;
  }
}