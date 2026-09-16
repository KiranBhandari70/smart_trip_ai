import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

pw.Page buildBudgetPage(Map<String, dynamic> itinerary) {
  final budget = itinerary["budgetBreakdown"] ?? {};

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
            "Budget Breakdown",
            style: PdfTheme.title(),
          ),

          pw.SizedBox(height: 25),

          _budgetCard(
            "Accommodation",
            budget["accommodation"]?.toString() ?? "-",
          ),

          pw.SizedBox(height: 15),

          _budgetCard(
            "Food",
            budget["food"]?.toString() ?? "-",
          ),

          pw.SizedBox(height: 15),

          _budgetCard(
            "Transportation",
            budget["transport"]?.toString() ?? "-",
          ),

          pw.SizedBox(height: 15),

          _budgetCard(
            "Activities",
            budget["activities"]?.toString() ?? "-",
          ),

          pw.Spacer(),

          pw.Divider(),

          buildFooter(context),

          pw.Row(
            mainAxisAlignment:
            pw.MainAxisAlignment.spaceBetween,
            children: [

              pw.Text(
                "Estimated Total",
                style: pw.TextStyle(
                  font: PdfAssets.bold,
                  fontSize: 18,
                ),
              ),

              pw.Text(
                "NPR ${itinerary["estimatedBudget"] ?? "-"}",
                style: pw.TextStyle(
                  font: PdfAssets.bold,
                  color: PdfTheme.secondary,
                  fontSize: 20,
                ),
              ),

            ],
          ),
        ],
      );
    },
  );
}

pw.Widget _budgetCard(
    String title,
    String value,
    ) {
  return pw.Container(
    width: double.infinity,
    padding: const pw.EdgeInsets.all(18),

    decoration: PdfTheme.cardDecoration(),

    child: pw.Row(
      mainAxisAlignment:
      pw.MainAxisAlignment.spaceBetween,

      children: [

        pw.Text(
          title,
          style: PdfTheme.heading(),
        ),

        pw.Text(
          "NPR $value",
          style: pw.TextStyle(
            font: PdfAssets.bold,
            fontSize: 16,
            color: PdfTheme.primary,
          ),
        ),

      ],
    ),
  );
}