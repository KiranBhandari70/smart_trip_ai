import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import '../widgets/itinerary_map_card.dart';
import 'footer.dart';

void buildItineraryPages(pw.Document pdf, Map<String, dynamic> itinerary) {
  final days = itinerary["days"] as List<dynamic>? ?? [];

  for (final day in days) {
    if (day is! Map) continue;
    final activities = sortScheduleChronologically(
      (day["activities"] as List<dynamic>? ?? [])
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .toList(),
    );

    pdf.addPage(
      pw.MultiPage(
        pageFormat: PdfPageFormat.a4,
        margin: const pw.EdgeInsets.all(35),
        footer: (context) => pw.Column(
          children: [
            pw.Divider(),
            buildFooter(context),
          ],
        ),
        build: (context) => [
          pw.Text("Day ${day["day"]}", style: PdfTheme.title()),
          pw.SizedBox(height: 8),
          if (day["theme"] != null)
            pw.Text(day["theme"].toString(), style: PdfTheme.caption()),
          pw.SizedBox(height: 20),
          ...activities.map(_activityCard),
        ],
      ),
    );
  }
}

pw.Widget _activityCard(Map<String, dynamic> activity) {
  return pw.Container(
    margin: const pw.EdgeInsets.only(bottom: 15),
    padding: const pw.EdgeInsets.all(15),
    decoration: PdfTheme.cardDecoration(),
    child: pw.Column(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [
        pw.Row(
          mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
          children: [
            pw.Expanded(
              child: pw.Text(
                activity["title"]?.toString() ?? "",
                style: pw.TextStyle(font: PdfAssets.bold, fontSize: 16),
              ),
            ),
            pw.Text(
              "${activity["startTime"] ?? ""}${activity["endTime"] == null ? "" : "–${activity["endTime"]}"}",
              style: PdfTheme.caption(),
            ),
          ],
        ),
        pw.SizedBox(height: 8),
        if (activity["description"] != null)
          pw.Text(activity["description"].toString(), style: PdfTheme.body()),
        if (activity["visitDurationHours"] != null ||
            activity["distanceFromPreviousKm"] != null ||
            activity["travelTimeHours"] != null)
          pw.Text(
            [
              if (activity["visitDurationHours"] != null)
                "Visit ${activity["visitDurationHours"]} h",
              if (activity["distanceFromPreviousKm"] != null)
                "${activity["distanceFromPreviousKm"]} km from previous stop",
              if (activity["travelTimeHours"] != null)
                "${activity["travelTimeHours"]} h travel",
            ].join(" • "),
            style: PdfTheme.caption(),
          ),
        if (activity["travelInfo"] != null) ...[
          pw.SizedBox(height: 10),
          pw.Text("Travel", style: PdfTheme.heading()),
          pw.Text(activity["travelInfo"].toString(), style: PdfTheme.body()),
        ],
        if (activity["estimatedCost"] != null) ...[
          pw.SizedBox(height: 10),
          pw.Text("Estimated Cost", style: PdfTheme.heading()),
          pw.Text("NPR ${activity["estimatedCost"]}", style: PdfTheme.body()),
        ],
        if (activity["attractionFeeStatus"] == "unknown")
          pw.Text("Entry fee unknown", style: PdfTheme.caption()),
      ],
    ),
  );
}
