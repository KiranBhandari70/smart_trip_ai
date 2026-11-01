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

class PdfService {
  static const String _pdfCounterKey = 'trip_itinerary_pdf_counter';
  static int _sessionCounter = 0;

  static Future<int> _nextPdfNumber() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final next = (prefs.getInt(_pdfCounterKey) ?? _sessionCounter) + 1;
      _sessionCounter = next;
      await prefs.setInt(_pdfCounterKey, next);
      return next;
    } catch (_) {
      _sessionCounter += 1;
      return _sessionCounter;
    }
  }

  static Future<void> saveTripPdf(
    BuildContext context,
    Map<String, dynamic> itinerary,
  ) async {
    await PdfAssets.initialize();
    try {
      final pdf = pw.Document();

      pdf.addPage(buildCoverPage(itinerary));
      pdf.addPage(buildSummaryPage(itinerary));
      pdf.addPage(buildBudgetPage(itinerary));
      buildItineraryPages(pdf, itinerary);
      pdf.addPage(buildHotelPage(itinerary));
      pdf.addPage(buildRestaurantPage(itinerary));

      final Uint8List pdfBytes = Uint8List.fromList(await pdf.save());
      final int sequenceNumber = await _nextPdfNumber();
      final String fileName = "Trip_Itinerary_$sequenceNumber.pdf";

      final params = SaveFileDialogParams(
        data: pdfBytes,
        fileName: fileName,
      );

      final savedPath = await FlutterFileDialog.saveFile(params: params);

      if (!context.mounted) return;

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

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text("Failed to save PDF\n$e"),
        ),
      );
    }
  }
}
