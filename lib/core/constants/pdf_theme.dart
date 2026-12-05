// This file defines the color palette, spacing values, text styles, and card borders for PDF exports.
// Centralizing PDF styling keeps downloaded trip itineraries clean and visually consistent.

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import 'pdf_assets.dart';

// Static theme helper containing colors, padding constants, and reusable PDF widget styles.
class PdfTheme {
  // Private constructor so PdfTheme is only used through its static members.
  PdfTheme._();

  // Brand colors for primary highlights, secondary accents, and warm badges in the PDF.
  static const primary = PdfColor.fromInt(0xFF2563EB);
  static const secondary = PdfColor.fromInt(0xFF0F766E);
  static const accent = PdfColor.fromInt(0xFFF59E0B);

  // Dark slate color for main readable text and muted gray for secondary subtitles.
  static const text = PdfColor.fromInt(0xFF1E293B);
  static const subtitle = PdfColor.fromInt(0xFF64748B);

  // Light gray border and soft off-white page background colors.
  static const border = PdfColor.fromInt(0xFFE2E8F0);
  static const background = PdfColor.fromInt(0xFFF8FAFC);

  // Pure white color used inside itinerary content cards.
  static const white = PdfColors.white;

  // Standard spacing and padding measurements shared across PDF pages and cards.
  static const double pagePadding = 30;
  static const double cardPadding = 16;
  static const double spacing = 12;

  // Returns a large bold blue text style for the main trip title on the PDF cover/header.
  static pw.TextStyle title() {
    return pw.TextStyle(
      font: PdfAssets.bold,
      fontSize: 28,
      color: primary,
    );
  }

  // Returns a medium bold text style for day headers and section titles.
  static pw.TextStyle heading() {
    return pw.TextStyle(
      font: PdfAssets.bold,
      fontSize: 18,
      color: text,
    );
  }

  // Returns the standard regular font style for daily activity descriptions and notes.
  static pw.TextStyle body() {
    return pw.TextStyle(
      font: PdfAssets.regular,
      fontSize: 11,
      color: text,
    );
  }

  // Returns a smaller muted text style for footnotes, timestamps, and labels.
  static pw.TextStyle caption() {
    return pw.TextStyle(
      font: PdfAssets.regular,
      fontSize: 9,
      color: subtitle,
    );
  }

  // Builds a white rounded box with a thin gray border to wrap PDF sections neatly.
  static pw.BoxDecoration cardDecoration() {
    return pw.BoxDecoration(
      color: white,
      border: pw.Border.all(
        color: border,
      ),
      borderRadius: pw.BorderRadius.circular(12),
    );
  }
}
