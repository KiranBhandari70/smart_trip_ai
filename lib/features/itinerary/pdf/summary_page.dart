// PDF layout builder for the Trip Overview and Summary page in Smart Trip AI.
// Displays key trip facts in a 2x2 grid along with the narrative summary and transport details.

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

// Builds the A4 summary page with destination metadata, AI summary text, and transport info.
pw.Page buildSummaryPage(Map<String, dynamic> itinerary) {
  // Read destination, day count, estimated NPR budget, and travel style.
  final destination =
      (itinerary["destination"] ?? itinerary["title"] ?? "Unknown").toString();

  final duration =
      itinerary["totalDays"] ??
      itinerary["days"]?.length ??
      itinerary["duration"]?["value"] ??
      itinerary["duration"] ??
      0;

  final budget = itinerary["estimatedBudget"] ?? itinerary["budget"] ?? "-";

  final rawType =
      (itinerary["travelType"] ??
              itinerary["preferences"]?["travel_type"] ??
              "General")
          .toString();
  final travelType = rawType.isNotEmpty
      ? rawType[0].toUpperCase() + rawType.substring(1)
      : "General";
  // Extract optional intercity transportation route and fare source metadata.
  final aiResult = itinerary["aiResult"];
  final transport = aiResult is Map ? aiResult["transportation"] : null;
  final route = transport is List && transport.isNotEmpty
      ? transport.first
      : transport;
  final sources = aiResult is Map ? aiResult["sources"] : null;
  final transportSource = sources is Map ? sources["transportation"] : null;

  return pw.Page(
    pageTheme: pw.PageTheme(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.all(35),
    ),
    build: (context) {
      return pw.Column(
        crossAxisAlignment: pw.CrossAxisAlignment.start,
        children: [
          // Page title and four summary metric cards arranged in a wrap grid.
          pw.Text("Trip Overview", style: PdfTheme.title()),
          pw.SizedBox(height: 25),
          pw.Wrap(
            spacing: 15,
            runSpacing: 15,
            children: [
              _infoCard("Destination", destination),
              _infoCard("Duration", "$duration Days"),
              _infoCard("Travel Type", travelType),
              _infoCard("Budget", "NPR $budget"),
            ],
          ),
          // Written overview paragraph describing the trip.
          pw.SizedBox(height: 35),
          pw.Text("Trip Summary", style: PdfTheme.heading()),
          pw.SizedBox(height: 10),
          pw.Text(
            itinerary["summary"]?.toString() ?? "No summary available.",
            style: PdfTheme.body(),
          ),
          // Transportation route summary if returned by the AI planner.
          if (route is Map) ...[
            pw.SizedBox(height: 22),
            pw.Text("Transportation", style: PdfTheme.heading()),
            if (transportSource != null)
              pw.Text(
                "Fare source: $transportSource",
                style: PdfTheme.caption(),
              ),
            ...route.entries
                .where(
                  (entry) =>
                      entry.value != null &&
                      entry.value is! Map &&
                      entry.value is! List,
                )
                .take(5)
                .map(
                  (entry) => pw.Text(
                    "${entry.key.toString().replaceAll('_', ' ')}: ${entry.value}",
                    style: PdfTheme.body(),
                  ),
                ),
          ],
          pw.Spacer(),
          pw.Divider(),
          buildFooter(context),
        ],
      );
    },
  );
}

// Helper widget that renders a fixed-width summary stat box on the overview page.
pw.Widget _infoCard(String title, String value) {
  return pw.Container(
    width: 220,
    padding: const pw.EdgeInsets.all(16),
    decoration: PdfTheme.cardDecoration(),
    child: pw.Column(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [
        pw.Text(title, style: PdfTheme.caption()),
        pw.SizedBox(height: 8),
        pw.Text(value, style: pw.TextStyle(font: PdfAssets.bold, fontSize: 16)),
      ],
    ),
  );
}
