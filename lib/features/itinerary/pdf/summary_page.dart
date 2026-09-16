import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

pw.Page buildSummaryPage(Map<String, dynamic> itinerary) {
  final destination =
      itinerary["destination"] ??
          itinerary["title"] ??
          "Unknown";

  final duration =
      itinerary["days"]?.length ??
          itinerary["duration"] ??
          0;

  final budget =
      itinerary["estimatedBudget"] ??
          itinerary["budget"] ??
          "-";

  final travelType =
      itinerary["travelType"] ??
          "General";

  return pw.Page(
    pageTheme: pw.PageTheme(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.all(35),
    ),
    build: (context) {
      return pw.Column(
        crossAxisAlignment: pw.CrossAxisAlignment.start,
        children: [

          pw.Text(
            "Trip Overview",
            style: PdfTheme.title(),
          ),

          pw.SizedBox(height: 25),

          pw.Wrap(
            spacing: 15,
            runSpacing: 15,
            children: [

              _infoCard(
                "Destination",
                destination,
              ),

              _infoCard(
                "Duration",
                "$duration Days",
              ),

              _infoCard(
                "Travel Type",
                travelType,
              ),

              _infoCard(
                "Budget",
                "NPR $budget",
              ),

            ],
          ),

          pw.SizedBox(height: 35),

          pw.Text(
            "Trip Summary",
            style: PdfTheme.heading(),
          ),

          pw.SizedBox(height: 10),

          pw.Text(
            itinerary["summary"] ??
                "No summary available.",
            style: PdfTheme.body(),
          ),

          buildFooter(context),


        ],
      );
    },
  );
}

pw.Widget _infoCard(
    String title,
    String value,
    ) {
  return pw.Container(
    width: 220,
    padding: const pw.EdgeInsets.all(16),

    decoration: PdfTheme.cardDecoration(),

    child: pw.Column(
      crossAxisAlignment:
      pw.CrossAxisAlignment.start,

      children: [

        pw.Text(
          title,
          style: PdfTheme.caption(),
        ),

        pw.SizedBox(height: 8),

        pw.Text(
          value,
          style: pw.TextStyle(
            font: PdfAssets.bold,
            fontSize: 16,
          ),
        ),

      ],
    ),
  );
}