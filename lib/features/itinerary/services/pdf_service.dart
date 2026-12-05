// Service that assembles and exports a complete trip itinerary as a downloadable PDF file.
// Combines cover, summary, budget, daily schedule, hotel, and dining pages and opens the native save dialog.

import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_file_dialog/flutter_file_dialog.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:shared_preferences/shared_preferences.dart';
import '../../../core/constants/pdf_assets.dart';
import '../pdf/budget_card.dart';
import '../pdf/cover_page.dart';
import '../pdf/hotel_card.dart';
import '../pdf/itinerary_day.dart';
import '../pdf/restaurant_card.dart';
import '../pdf/summary_page.dart';

// Utility class providing static methods for generating numbered PDF files and saving them to device storage.
class PdfService {
  static const String _pdfCounterKey = 'trip_itinerary_pdf_counter';
  static int _sessionCounter = 0;

  // Increments and returns a persistent counter so each exported PDF gets a unique sequential filename.
  static Future<int> _nextPdfNumber() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final next = (prefs.getInt(_pdfCounterKey) ?? _sessionCounter) + 1;
      _sessionCounter = next;
      await prefs.setInt(_pdfCounterKey, next);
      return next;
    } catch (_) {
      // Fall back to an in-memory counter if SharedPreferences is unavailable.
      _sessionCounter += 1;
      return _sessionCounter;
    }
  }

  // Builds the multi-page PDF document for an itinerary and prompts the user to save it on their device.
  static Future<void> saveTripPdf(
    BuildContext context,
    Map<String, dynamic> itinerary,
  ) async {
    // Load fonts and logo assets required by the PDF pages before building the document.
    await PdfAssets.initialize();
    try {
      final pdf = pw.Document();

      // Add cover, overview, budget, daily itinerary, accommodation, and dining pages in order.
      pdf.addPage(buildCoverPage(itinerary));
      pdf.addPage(buildSummaryPage(itinerary));
      pdf.addPage(buildBudgetPage(itinerary));
      buildItineraryPages(pdf, itinerary);
      pdf.addPage(buildHotelPage(itinerary));
      pdf.addPage(buildRestaurantPage(itinerary));

      // Serialize the PDF into bytes and open the platform file-save dialog.
      final Uint8List pdfBytes = Uint8List.fromList(await pdf.save());
      final int sequenceNumber = await _nextPdfNumber();
      final String fileName = "Trip_Itinerary_$sequenceNumber.pdf";

      final params = SaveFileDialogParams(
        data: pdfBytes,
        fileName: fileName,
      );

      final savedPath = await FlutterFileDialog.saveFile(params: params);

      if (!context.mounted) return;

      // Show a confirmation or cancellation SnackBar depending on user action.
      if (savedPath != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text("✅ Saved as $fileName!"),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text("Save cancelled."),
          ),
        );
      }
    } catch (e) {
      debugPrint(e.toString());

      if (!context.mounted) return;

      // Notify the user if PDF creation or saving fails.
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text("Failed to save PDF\n$e"),
        ),
      );
    }
  }
}
