// PDF layout builder for the front cover page of exported trip itineraries.
// Displays the Smart Trip AI branding, trip title, duration, travel style, and budget highlight.

import 'package:intl/intl.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import '../models/trip_model.dart';
import 'footer.dart';

// Builds the branded A4 cover page for the exported PDF document.
pw.Page buildCoverPage(Map<String, dynamic> itinerary) {
  // Format today's date and read key summary values from the itinerary.
  final now = DateFormat("MMMM d, yyyy").format(DateTime.now());

  final destination = formatTripDisplayTitle(
    itinerary,
    fallback: "Your Destination",
  );

  final duration =
      itinerary["totalDays"] ??
      itinerary["days"]?.length ??
      itinerary["duration"]?["value"] ??
      itinerary["duration"] ??
      0;

  // Capitalize the travel type label for clean presentation on the cover card.
  final rawType =
      (itinerary["travelType"] ??
              itinerary["preferences"]?["travel_type"] ??
              "Personalized Trip")
          .toString();
  final travelType = rawType.isNotEmpty
      ? rawType[0].toUpperCase() + rawType.substring(1)
      : "Personalized Trip";

  final budget =
      itinerary["estimatedBudget"] ??
      itinerary["budget"] ??
      "-";

  return pw.Page(
    pageTheme: pw.PageTheme(
      margin: const pw.EdgeInsets.all(40),
      pageFormat: PdfPageFormat.a4,
    ),
    build: (context) {
      return pw.Container(
        width: double.infinity,
        child: pw.Column(
          mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
          children: [
            // App logo and Smart Trip AI title header.
            pw.SizedBox(),
            pw.Image(
              PdfAssets.logo,
              width: 100,
            ),
            pw.SizedBox(height: 25),
            pw.Text(
              "SMART TRIP AI",
              style: PdfTheme.title(),
            ),
            pw.SizedBox(height: 8),
            pw.Text(
              "Your Intelligent Travel Planner",
              style: PdfTheme.caption(),
            ),
            pw.SizedBox(height: 40),
            // Center highlight card showing destination, days, travel type, and NPR budget.
            pw.Container(
              width: double.infinity,
              padding: const pw.EdgeInsets.all(20),
              decoration: PdfTheme.cardDecoration(),
              child: pw.Column(
                children: [
                  pw.Text(
                    destination.toString(),
                    style: PdfTheme.heading(),
                  ),
                  pw.SizedBox(height: 15),
                  pw.Text(
                    "$duration Days • $travelType",
                    style: PdfTheme.body(),
                  ),
                  pw.SizedBox(height: 10),
                  pw.Text(
                    "Estimated Budget",
                    style: PdfTheme.caption(),
                  ),
                  pw.Text(
                    "NPR $budget",
                    style: pw.TextStyle(
                      font: PdfAssets.bold,
                      fontSize: 22,
                      color: PdfTheme.secondary,
                    ),
                  ),
                ],
              ),
            ),
            // Generation date stamp and bottom page footer.
            pw.Spacer(),
            pw.Text(
              "Personalized AI Travel Itinerary",
              style: PdfTheme.heading(),
            ),
            pw.SizedBox(height: 10),
            pw.Text(
              "Generated on $now",
              style: PdfTheme.caption(),
            ),
            pw.SizedBox(height: 20),
            pw.Divider(),
            buildFooter(context),
          ],
        ),
      );
    },
  );
}
