// This file loads and caches custom fonts and the app logo for exported trip PDF files.
// Preloading these assets ensures the PDF generator can render styled text and branding offline.

import 'package:flutter/services.dart';
import 'package:pdf/widgets.dart' as pw;

// Static utility class that holds Poppins fonts and the logo image for PDF documents.
class PdfAssets {
  // Private constructor prevents creating instances since all fields and methods are static.
  PdfAssets._();

  // Regular and bold Poppins font objects used for styling PDF text.
  static late pw.Font regular;
  static late pw.Font bold;

  // In-memory image of the Smart Trip AI logo placed in the PDF header.
  static late pw.MemoryImage logo;

  // Tracks whether the fonts and logo have already been loaded so we do not load them twice.
  static bool _initialized = false;

  // Loads the Poppins font files and logo PNG from the app bundle into memory once.
  static Future<void> initialize() async {
    // Skip loading if initialize was already called earlier in this app session.
    if (_initialized) return;

    // Load the regular weight Poppins font for body and caption text in PDFs.
    regular = pw.Font.ttf(
      await rootBundle.load("assets/fonts/Poppins-Regular.ttf"),
    );

    // Load the bold weight Poppins font for titles and section headings in PDFs.
    bold = pw.Font.ttf(
      await rootBundle.load("assets/fonts/Poppins-Bold.ttf"),
    );

    // Read the raw bytes of the app logo image from bundled assets.
    final ByteData logoData =
    await rootBundle.load("assets/logo.png");

    // Convert the raw byte data into a PDF-compatible memory image.
    logo = pw.MemoryImage(
      logoData.buffer.asUint8List(),
    );

    // Mark assets as ready so future PDF exports reuse them immediately.
    _initialized = true;
  }
}
