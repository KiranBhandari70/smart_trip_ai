// PDF layout builder for the trip budget breakdown page in Smart Trip AI.
// Renders category costs, total NPR estimate, and AI budget recommendations on an A4 page.

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

// Builds the full A4 PDF page showing the category-wise budget breakdown and tips.
pw.Page buildBudgetPage(Map<String, dynamic> itinerary) {
  // Extract cost breakdown, GA allocation, and unpriced attraction metadata.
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
  // Extract upgrade ideas and money-saving alternatives from budget recommendations.
  final rawRecs =
      itinerary["budgetRecommendations"] ??
      (aiResult is Map ? aiResult["budget_recommendations"] : null);
  final upgrades = rawRecs is Map && rawRecs["upgrade_options"] is List
      ? (rawRecs["upgrade_options"] as List).whereType<Map>().toList()
      : const <Map>[];
  final savers = rawRecs is Map && rawRecs["cheaper_alternatives"] is List
      ? (rawRecs["cheaper_alternatives"] as List).whereType<Map>().toList()
      : const <Map>[];

  return pw.Page(
    pageTheme: pw.PageTheme(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.all(35),
    ),
    build: (context) {
      return pw.Column(
        crossAxisAlignment: pw.CrossAxisAlignment.start,
        children: [
          // Page heading and category cost cards.
          pw.Text("Budget Breakdown", style: PdfTheme.title()),
          pw.SizedBox(height: 18),
          _budgetCard(
            "Accommodation",
            budget["accommodation"]?.toString() ?? "-",
          ),
          pw.SizedBox(height: 10),
          _budgetCard("Food", budget["food"]?.toString() ?? "-"),
          pw.SizedBox(height: 10),
          _budgetCard(
            "Transportation",
            (budget["transport"] ?? budget["transportation"])?.toString() ??
                "-",
          ),
          pw.SizedBox(height: 10),
          _budgetCard(
            "Activities",
            (budget["attractions"] ?? budget["activities"])?.toString() ?? "-",
          ),
          pw.SizedBox(height: 10),
          _budgetCard(
            "Miscellaneous",
            budget["miscellaneous"]?.toString() ?? "-",
          ),
          // Note any attractions whose entry fees were unknown in the dataset.
          if (unpricedIds is List && unpricedIds.isNotEmpty) ...[
            pw.SizedBox(height: 8),
            pw.Text(
              "Attraction entry prices are unknown for ${unpricedIds.length} attraction(s); they are not treated as free.",
              style: PdfTheme.caption(),
            ),
          ],
          pw.SizedBox(height: 16),
          // Display the overall estimated trip budget in NPR.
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
          // Show the genetic algorithm target budget allocation if available.
          if (allocation is Map && allocation["total"] != null) ...[
            pw.SizedBox(height: 6),
            pw.Text(
              "GA budget allocation (not actual spending): NPR ${allocation["total"]}",
              style: PdfTheme.caption(),
            ),
          ],
          // Render optional AI budget upgrades and cheaper alternatives.
          if (upgrades.isNotEmpty || savers.isNotEmpty) ...[
            pw.SizedBox(height: 18),
            pw.Text(
              "Budget Intelligence & Recommendations",
              style: PdfTheme.heading(),
            ),
            pw.SizedBox(height: 8),
            if (upgrades.isNotEmpty) ...[
              pw.Text("Slight Budget Upgrades:", style: PdfTheme.caption()),
              pw.SizedBox(height: 4),
              ...upgrades.take(3).map(
                (up) => pw.Padding(
                  padding: const pw.EdgeInsets.only(bottom: 4),
                  child: pw.Text(
                    "• ${up["message"] ?? up["title"] ?? ""}",
                    style: PdfTheme.body(),
                  ),
                ),
              ),
            ],
            if (savers.isNotEmpty) ...[
              pw.SizedBox(height: 6),
              pw.Text(
                "Alternative Cheaper Options:",
                style: PdfTheme.caption(),
              ),
              pw.SizedBox(height: 4),
              ...savers.take(3).map(
                (alt) => pw.Padding(
                  padding: const pw.EdgeInsets.only(bottom: 4),
                  child: pw.Text(
                    "• ${alt["message"] ?? alt["title"] ?? ""}",
                    style: PdfTheme.body(),
                  ),
                ),
              ),
            ],
          ],
          // Push the divider and page footer to the bottom of the page.
          pw.Spacer(),
          pw.Divider(),
          buildFooter(context),
        ],
      );
    },
  );
}

// Helper widget that renders a single bordered row card for one budget category.
pw.Widget _budgetCard(String title, String value) {
  return pw.Container(
    width: double.infinity,
    padding: const pw.EdgeInsets.all(14),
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
