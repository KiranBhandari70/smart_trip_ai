import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_file_dialog/flutter_file_dialog.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

class PdfService {
  static Future<void> saveTripPdf(
      BuildContext context,
      Map<String, dynamic> itinerary,
      ) async {
    try {
      final pdf = pw.Document();

      final days = itinerary["days"] as List<dynamic>? ?? [];

      pdf.addPage(
        pw.MultiPage(
          pageFormat: PdfPageFormat.a4,
          build: (context) => [
            pw.Header(
              level: 0,
              child: pw.Text(
                itinerary["title"] ?? "Trip Itinerary",
                style: pw.TextStyle(
                  fontSize: 24,
                  fontWeight: pw.FontWeight.bold,
                ),
              ),
            ),

            if (itinerary["summary"] != null)
              pw.Padding(
                padding: const pw.EdgeInsets.only(bottom: 15),
                child: pw.Text(itinerary["summary"]),
              ),

            ...days.map((day) {
              final activities =
                  day["activities"] as List<dynamic>? ?? [];

              return pw.Column(
                crossAxisAlignment: pw.CrossAxisAlignment.start,
                children: [
                  pw.Header(
                    level: 1,
                    text: "Day ${day["day"]}",
                  ),

                  ...activities.map((activity) {
                    return pw.Container(
                      margin: const pw.EdgeInsets.only(bottom: 10),
                      child: pw.Column(
                        crossAxisAlignment:
                        pw.CrossAxisAlignment.start,
                        children: [
                          pw.Text(
                            "${activity["startTime"] ?? ""} - ${activity["title"] ?? ""}",
                            style: pw.TextStyle(
                              fontWeight: pw.FontWeight.bold,
                            ),
                          ),

                          if (activity["description"] != null)
                            pw.Text(activity["description"]),

                          if (activity["travelInfo"] != null)
                            pw.Text(
                              "Travel: ${activity["travelInfo"]}",
                            ),
                        ],
                      ),
                    );
                  }),

                  pw.SizedBox(height: 15),
                ],
              );
            }),

            pw.Divider(),

            pw.Text(
              "Estimated Budget: NPR ${itinerary["estimatedBudget"] ?? "-"}",
              style: pw.TextStyle(
                fontWeight: pw.FontWeight.bold,
              ),
            ),
          ],
        ),
      );

      final Uint8List pdfBytes = Uint8List.fromList(await pdf.save());

      final params = SaveFileDialogParams(
        data: pdfBytes,
        fileName: "Trip_Itinerary.pdf",
      );

      final savedPath =
      await FlutterFileDialog.saveFile(params: params);

      if (!context.mounted) return;

      if (savedPath != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              "✅ PDF saved successfully!",
            ),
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