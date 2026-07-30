import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import 'pdf_assets.dart';

class PdfTheme {
  PdfTheme._();

  // Colors
  static const primary = PdfColor.fromInt(0xFF2563EB);
  static const secondary = PdfColor.fromInt(0xFF0F766E);
  static const accent = PdfColor.fromInt(0xFFF59E0B);

  static const text = PdfColor.fromInt(0xFF1E293B);
  static const subtitle = PdfColor.fromInt(0xFF64748B);

  static const border = PdfColor.fromInt(0xFFE2E8F0);
  static const background = PdfColor.fromInt(0xFFF8FAFC);

  static const white = PdfColors.white;

  static const double pagePadding = 30;
  static const double cardPadding = 16;
  static const double spacing = 12;

  static pw.TextStyle title() {
    return pw.TextStyle(
      font: PdfAssets.bold,
      fontSize: 28,
      color: primary,
    );
  }

  static pw.TextStyle heading() {
    return pw.TextStyle(
      font: PdfAssets.bold,
      fontSize: 18,
      color: text,
    );
  }

  static pw.TextStyle body() {
    return pw.TextStyle(
      font: PdfAssets.regular,
      fontSize: 11,
      color: text,
    );
  }

  static pw.TextStyle caption() {
    return pw.TextStyle(
      font: PdfAssets.regular,
      fontSize: 9,
      color: subtitle,
    );
  }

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