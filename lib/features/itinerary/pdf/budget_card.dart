import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

pw.Page buildBudgetPage(Map<String, dynamic> itinerary) {
  final budget = itinerary["budgetBreakdown"] ?? {};
  final allocation = itinerary["budgetAllocation"] ?? {};
  final aiResult = itinerary["aiResult"];
  final budgetResult = aiResult is Map ? aiResult["budget_optimization"] : null;
  final priceSources = budgetResult is Map
      ? budgetResult["price_sources"]
      : null;
  final unpricedIds = priceSources is Map
      ? priceSources["unpriced_attraction_ids"]
      : null;

  return pw.Page(
    pageTheme: pw.PageTheme(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.all(35),
    ),
    build: (context) {
      return pw.Column(
        crossAxisAlignment: pw.CrossAxisAlignment.start,
        children: [
          pw.Text("Budget Breakdown", style: PdfTheme.title()),

          pw.SizedBox(height: 25),

          _budgetCard(
            "Accommodation",
            budget["accommodation"]?.toString() ?? "-",
          ),

          pw.SizedBox(height: 15),

          _budgetCard("Food", budget["food"]?.toString() ?? "-"),

          pw.SizedBox(height: 15),

          _budgetCard(
            "Transportation",
            (budget["transport"] ?? budget["transportation"])?.toString() ??
                "-",
          ),

          pw.SizedBox(height: 15),

          _budgetCard(
            "Activities",
            (budget["attractions"] ?? budget["activities"])?.toString() ?? "-",
          ),

          pw.SizedBox(height: 15),

          _budgetCard(
            "Miscellaneous",
            budget["miscellaneous"]?.toString() ?? "-",
          ),

          if (unpricedIds is List && unpricedIds.isNotEmpty) ...[
            pw.SizedBox(height: 12),
            pw.Text(
              "Attraction entry prices are unknown for ${unpricedIds.length} attraction(s); they are not treated as free.",
              style: PdfTheme.caption(),
            ),
          ],

          pw.Spacer(),

          pw.Divider(),

          buildFooter(context),

          pw.Row(
            mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
            children: [
              pw.Text(
                "Estimated Total",
                style: pw.TextStyle(font: PdfAssets.bold, fontSize: 18),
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
          if (allocation is Map && allocation["total"] != null) ...[
            pw.SizedBox(height: 10),
            pw.Text(
              "GA budget allocation (not actual spending): NPR ${allocation["total"]}",
              style: PdfTheme.caption(),
            ),
          ],
        ],
      );
    },
  );
}

pw.Widget _budgetCard(String title, String value) {
  return pw.Container(
    width: double.infinity,
    padding: const pw.EdgeInsets.all(18),

    decoration: PdfTheme.cardDecoration(),

    child: pw.Row(
      mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,

      children: [
        pw.Text(title, style: PdfTheme.heading()),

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
