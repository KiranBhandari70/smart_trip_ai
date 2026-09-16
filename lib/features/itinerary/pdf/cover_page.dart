import 'package:intl/intl.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

pw.Page buildCoverPage(Map<String, dynamic> itinerary) {
  final now = DateFormat("MMMM d, yyyy").format(DateTime.now());

  final destination =
      itinerary["destination"] ??
          itinerary["title"] ??
          "Your Destination";

  final duration =
      itinerary["days"]?.length ??
          itinerary["duration"] ??
          0;

  final travelType =
      itinerary["travelType"] ??
          "Personalized Trip";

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

            pw.SizedBox(),

            // Logo
            pw.Image(
              PdfAssets.logo,
              width: 100,
            ),

            pw.SizedBox(height: 25),

            // App Name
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

            pw.Container(
              width: double.infinity,

              padding: const pw.EdgeInsets.all(20),

              decoration: PdfTheme.cardDecoration(),

              child: pw.Column(
                children: [

                  pw.Text(
                    destination,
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

            pw.Spacer(),

            pw.Divider(),

            buildFooter(context),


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
          ],
        ),
      );
    },
  );
}